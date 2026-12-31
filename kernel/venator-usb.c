// SPDX-License-Identifier: GPL-2.0-only
/*
 * venator-usb.c — USB charging while the laptop is off.
 *
 * WMI interface APGeAction, method 1 (SetFunction) and 2 (GetFunction),
 * setting 4. The values come from Linuwu-Sense; Acer's own code for this is
 * in its separate Quick Access app. In hex they are plain bytes:
 *
 *   SET in : 04 FLAGS PERCENT 00 00 00 00 00
 *   GET in : 04 00 00 00 00 00 00 00
 *   out    : 00 FLAGS PERCENT 00 ...      byte 0 = status, 0 is success
 *
 *   FLAGS   0x0f = on, 0x1f = off
 *   PERCENT 10, 20 or 30: charging stops when the battery drops to this
 *
 * The firmware handles the call in SMM, so nothing here can be checked from
 * its ACPI code. Writes are refused unless the current state reads back in
 * exactly this layout.
 *
 * Sysfs: /sys/class/venator/usb0/off_charging (RW; 0 = off, 10, 20, 30)
 */

#include <linux/acpi.h>
#include <linux/device.h>
#include <linux/err.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <linux/wmi.h>

#include "venator.h"

#define APGE_SET_FUNCTION  0x01
#define APGE_GET_FUNCTION  0x02
#define APGE_USB_CHARGING  0x04
#define USB_CHARGING_ON    0x0f
#define USB_CHARGING_OFF   0x1f

struct venator_usb {
	struct wmi_device *wdev;
	struct device     *class_dev;
};

static struct venator_usb *the_usb;     /* singleton */

/* Caller holds venator_wmi_lock. */
static int apge_call(struct venator_usb *usb, u8 method, u8 flags, u8 percent,
		     u8 reply[4])
{
	u8 in_buf[8] = { APGE_USB_CHARGING, flags, percent };
	struct acpi_buffer in  = { sizeof(in_buf), in_buf };
	struct acpi_buffer out = { ACPI_ALLOCATE_BUFFER, NULL };
	union acpi_object *obj;
	int ret = 0;

	if (ACPI_FAILURE(wmidev_evaluate_method(usb->wdev, 0, method,
						&in, &out)))
		return -EIO;

	obj = out.pointer;
	if (!obj || obj->type != ACPI_TYPE_BUFFER || obj->buffer.length < 4)
		ret = -EOPNOTSUPP;
	else
		memcpy(reply, obj->buffer.pointer, 4);
	kfree(out.pointer);
	return ret;
}

/* Ask for the state until two replies in a row are the same; see
 * venator_wmi_lock, which the caller holds.
 */
static int apge_get(struct venator_usb *usb, u8 reply[4])
{
	bool have_last = false;
	int i, err = -EIO;
	u8 last[4];

	for (i = 0; i < VENATOR_WMI_TRIES; i++) {
		err = apge_call(usb, APGE_GET_FUNCTION, 0, 0, reply);
		if (err) {
			have_last = false;
			continue;
		}
		if (have_last && !memcmp(last, reply, sizeof(last)))
			return 0;
		memcpy(last, reply, sizeof(last));
		have_last = true;
	}
	return err ? err : -EIO;
}

static bool percent_is_known(unsigned int percent)
{
	return percent == 10 || percent == 20 || percent == 30;
}

/* 0 = off, else the percentage; -EOPNOTSUPP for a reply we don't know. */
static int usb_charging_get(struct venator_usb *usb)
{
	u8 r[4];
	int err = apge_get(usb, r);

	if (err)
		return err;
	dev_dbg(&usb->wdev->dev, "usb charging state %4ph\n", r);
	if (r[0] != 0 || r[3] != 0 || !percent_is_known(r[2]))
		return -EOPNOTSUPP;
	if (r[1] == USB_CHARGING_ON)
		return r[2];
	return r[1] == USB_CHARGING_OFF ? 0 : -EOPNOTSUPP;
}

static ssize_t off_charging_show(struct device *dev,
				 struct device_attribute *attr, char *buf)
{
	struct venator_usb *usb = dev_get_drvdata(dev);
	int v;

	mutex_lock(&venator_wmi_lock);
	v = usb_charging_get(usb);
	mutex_unlock(&venator_wmi_lock);
	return v < 0 ? v : sysfs_emit(buf, "%d\n", v);
}

static ssize_t off_charging_store(struct device *dev,
				  struct device_attribute *attr,
				  const char *buf, size_t count)
{
	struct venator_usb *usb = dev_get_drvdata(dev);
	unsigned int percent;
	u8 r[4];
	int err = kstrtouint(buf, 10, &percent);

	if (err)
		return err;
	if (percent != 0 && !percent_is_known(percent))
		return -EINVAL;

	mutex_lock(&venator_wmi_lock);
	err = usb_charging_get(usb);
	if (err >= 0)
		err = apge_call(usb, APGE_SET_FUNCTION,
				percent ? USB_CHARGING_ON : USB_CHARGING_OFF,
				percent ? percent : 10, r);
	mutex_unlock(&venator_wmi_lock);
	if (err)
		return err;
	if (r[0] != 0) {
		dev_warn(&usb->wdev->dev,
			 "usb charging %u rejected (reply %4ph)\n", percent, r);
		return -EINVAL;
	}
	return count;
}
static DEVICE_ATTR_RW(off_charging);

static struct attribute *venator_usb_attrs[] = {
	&dev_attr_off_charging.attr,
	NULL,
};
ATTRIBUTE_GROUPS(venator_usb);

static int venator_usb_probe(struct wmi_device *wdev, const void *ctx)
{
	struct venator_usb *usb;
	u8 r[4];
	int state, err;

	if (the_usb)
		return -EBUSY;
	if (!venator_class)
		return -ENODEV;

	usb = kzalloc(sizeof(*usb), GFP_KERNEL);
	if (!usb)
		return -ENOMEM;
	usb->wdev = wdev;

	mutex_lock(&venator_wmi_lock);
	err = apge_get(usb, r);
	state = err ? err : usb_charging_get(usb);
	mutex_unlock(&venator_wmi_lock);
	if (err) {
		dev_info(&wdev->dev, "venator: no usb charging control (%d)\n",
			 err);
		goto out_free;
	}
	err = state;
	dev_info(&wdev->dev, "venator: usb charging state %4ph%s\n", r,
		 err < 0 ? ", not a known layout; disabled" : "");
	if (err < 0)
		goto out_free;

	usb->class_dev = device_create_with_groups(venator_class, &wdev->dev,
						   MKDEV(0, 0), usb,
						   venator_usb_groups, "usb0");
	if (IS_ERR(usb->class_dev)) {
		err = PTR_ERR(usb->class_dev);
		goto out_free;
	}
	dev_set_drvdata(&wdev->dev, usb);
	the_usb = usb;
	return 0;

out_free:
	kfree(usb);
	return err == -EOPNOTSUPP ? -ENODEV : err;
}

static void venator_usb_remove(struct wmi_device *wdev)
{
	struct venator_usb *usb = dev_get_drvdata(&wdev->dev);

	device_unregister(usb->class_dev);
	the_usb = NULL;
	kfree(usb);
}

static const struct wmi_device_id venator_usb_id_table[] = {
	{ .guid_string = VENATOR_APGE_GUID },
	{ }
};

static struct wmi_driver venator_usb_wmi_driver = {
	.driver = {
		.name = "venator-usb",
	},
	.id_table = venator_usb_id_table,
	.probe    = venator_usb_probe,
	.remove   = venator_usb_remove,
};

int venator_usb_init(void)
{
	return wmi_driver_register(&venator_usb_wmi_driver);
}

void venator_usb_exit(void)
{
	wmi_driver_unregister(&venator_usb_wmi_driver);
}
