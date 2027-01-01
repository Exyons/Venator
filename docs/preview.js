// Enhance the working Markdown example without requiring JavaScript to read it.
const sample = document.querySelector("#try-a-lighting-theme ~ .highlight");
if (sample) {
  const themes = {
    rainbow: "linear-gradient(105deg, #ff6779, #ffb54c, #d4ed61, #38efb1, #57caff, #9e83ff, #fa68e3)",
    ocean: "#47a9ff",
    sunset: "#ff8841",
    forest: "#52db8c",
    "cyber-mauve": "#e068ff",
    "red-alert": "#ff5252",
  };
  const preview = document.createElement("div");
  preview.className = "lighting";
  const board = document.createElement("div");
  board.className = "keyboard";
  board.setAttribute("aria-hidden", "true");
  // The left block follows the Lights / Keyboard screen's staggered layout.
  const rows = [
    "Esc F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 Prt Ins Del | ◀ ▶ ▸▸ ⏻",
    "~ 1 2 3 4 5 6 7 8 9 0 - = Back:2 | V Num / *",
    "Tab:1.5 Q W E R T Y U I O P [ ] \\:1.5 | 7 8 9 -",
    "Caps:1.8 A S D F G H J K L ; ' Enter:2.2 | 4 5 6 +",
    "Shift:2.3 Z X C V B N M , . / Shift:1.7 ↑ | 1 2 3 Ent",
    "Ctrl Fn Win Alt _:5 Alt ≡ Ctrl:2 ← ↓ | → 0 . spacer",
  ];
  for (const [y, row] of rows.entries()) {
    let x = 0;
    for (const keys of row.split(" | ")) {
      const section = document.createElement("div");
      for (const key of keys.split(" ")) {
        const [label, width = 1] = key.split(":");
        const cap = document.createElement("span");
        cap.style.flexGrow = width;
        cap.style.setProperty("--rainbow", "hsl(" + (x * 16 + y * 6) + " 95% 70%)");
        x += Number(width);
        if (label === "Ent") cap.className = "tall";
        if (label === "spacer") cap.className = "spacer";
        cap.textContent = label === "_" || label === "spacer" ? "" : label;
        section.append(cap);
      }
      board.append(section);
    }
  }

  const controls = document.createElement("div");
  controls.className = "themes";
  controls.setAttribute("role", "group");
  controls.setAttribute("aria-label", "Preview theme and show its command");
  const code = sample.querySelector("code");
  code.setAttribute("aria-live", "polite");
  for (const [name, colour] of Object.entries(themes)) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = name;
    button.style.setProperty("--swatch", colour);
    button.addEventListener("click", () => {
      for (const option of controls.children) {
        option.setAttribute("aria-pressed", String(option === button));
      }
      board.style.setProperty("--lighting", colour);
      board.classList.toggle("rainbow", name === "rainbow");
      code.textContent = "venator unified apply " + name;
    });
    controls.append(button);
  }
  preview.append(board, controls);
  sample.before(preview);
  controls.firstElementChild.click();
}
