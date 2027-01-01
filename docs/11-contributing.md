# Contributing

[Open an issue](https://github.com/Exyons/Venator/issues) or send a pull
request. Include your model, Linux distribution, kernel and Venator version
for hardware changes. See [how to report another laptop](MODELS.md#report-another-model).

Kernel contributions must be compatible with the project’s
[GPL-2.0-only licence](https://github.com/Exyons/Venator/blob/main/LICENSE).
Keep the base CLI usable with Python’s standard library.

## Roadmap

- Expand model coverage with tested keymaps and firmware reports.
- Add automatic, maximum and individual fan speed controls.
- Investigate the firmware’s 30-second keyboard timeout and heartbeat effect.
- Check whether the PH16-71 supports discrete graphics only, Windows key
  lock and CoolBoost.

## Test the terminal interface

These checks do not need laptop hardware. Run them from the repository root.

```bash
./packaging/test-install-tui.sh            # installing the terminal UI
cd tui                                     # the rest needs Blood 0.0.28
blood test && blood lint
blood build venator_tui.main --release -o build/venator-tui
python3 tests/cli.py && python3 tests/terminal.py
```

## Preview the documentation

The site uses MkDocs Material. Install the documentation tools in a
virtual environment, separate from Venator’s runtime.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-docs.txt
python -m mkdocs serve
```

Open [the local preview](http://127.0.0.1:8000/Venator/) while editing.
Add new pages to `mkdocs.yml` and link them from [the guide index](index.md).
Keep internal links relative so they work in GitHub’s Markdown viewer too.
The `docs/superpowers/` planning files stay out of the published site.

The [lighting examples](12-examples.md) come from `cli/designs/` and
`cli/animations/`. At build time `docs_hooks.py` reads the files as text
and adds the commands and source to the page. Edit a preset in its
original folder to update the example.

Run `python -m mkdocs build --strict` before submitting. This checks the
build and writes the static site to `build/docs/`. Commit the sources only.

## Publish the site

The [Documentation workflow](https://github.com/Exyons/Venator/actions)
checks pull requests and publishes changes to the docs, presets, build
hook, configuration or dependencies on `docs/github-pages` or `main`.
Both branches publish to [the same site](https://exyons.github.io/Venator/).
Keep the publishing branch up to date before pushing.

In **Settings → Pages**, select **GitHub Actions** as the source. The
`github-pages` environment must allow the publishing branch. Once the
workflow is on `main`, you can also run it manually there. See
[GitHub’s workflow guide](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

## Release Venator

1. Update `VERSION` in `cli/venator` and `tui/settings.blood`, `version`
   in `tui/package.blood`, `MODULE_VERSION` in `kernel/venator-main.c`,
   `PACKAGE_VERSION` in `kernel/dkms.conf` and the changelog.
2. Run `./packaging/build-release.sh`. It needs Blood 0.0.28, builds the
   terminal UI in `dist/` and writes its checksum to
   `packaging/venator-tui.sha256`. Commit that file.
3. Tag the commit on `main` (`v1.0`, `v1.1`, …) and publish a GitHub release
   for that tag with `dist/venator-tui-x86_64` from that same run. Until then
   the installer can't download the terminal UI for that version.

## Credits

- The Acer Linux community, including
  [Linuwu‑Sense](https://github.com/0x7375646F/Linuwu-Sense) and
  [acer‑predator‑turbo‑and‑rgb‑keyboard‑linux‑module](https://github.com/JafarAkhondali/acer-predator-turbo-and-rgb-keyboard-linux-module),
  for prior reverse‑engineering of the WMI paths.
- [OpenRGB](https://openrgb.org/) — the SDK capture that revealed the
  lightbar's Static (Direct) mode.
