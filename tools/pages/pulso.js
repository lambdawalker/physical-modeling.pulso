"use strict";
// Old bookmarks still open the original listening guide and its audio tools.
if (document.body.dataset.listening === "1" && location.hash &&
    !document.getElementById(location.hash.slice(1))) {
  location.replace("listening.html" + location.hash);
}

function selector(id, names, initial, change) {
  const box = document.querySelector('[data-selector="' + id + '"]');
  if (!box) return;
  const buttons = names.map((name, index) => {
    const button = document.createElement("button");
    button.textContent = name;
    button.addEventListener("click", () => {
      buttons.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
      change(index);
    });
    box.append(button);
    return button;
  });
  box.hidden = false;
  buttons[initial].click();
}

const table = document.querySelector("#routes");
if (table) {
  const rows = [...table.tBodies[0].rows];
  const values = rows.map(row => [...row.cells].map(cell => cell.textContent));
  selector("routes", ["One mix", "By instrument", "By mic"], 0, mode => {
    document.querySelector("#explain").textContent = [
      "All parts and Room reach the first pair. The rest are silent.",
      "Both microphones feed each part’s pair. Enable Room for the wet signal.",
      "The original pairs carry A. B follows the last original pair in part order."
    ][mode];
    table.tHead.rows[0].cells[1].textContent = ["Mix", "A + B", "Mic A"][mode];
    rows.forEach((row, i) => {
      row.cells[1].textContent = mode ? values[i][1] : "1";
      row.cells[2].textContent = mode ? values[i][2] : "In mix";
      row.cells[3].textContent = mode === 2 ? values[i][3] : "—";
    });
  });
}

selector("polar", ["Omni", "Cardioid", "Supercardioid", "Figure 8"], 1, index => {
  const k = [0, .5, .63, 1][index];
  document.querySelector("#pattern").textContent = [
    "An omni has equal sensitivity in every direction.",
    "The rear null of a cardioid faces away from the source.",
    "A small reversed lobe appears at the rear of a supercardioid.",
    "Both ends have equal sensitivity and opposite polarity. The sides are nulls."
  ][index];
  const lobes = document.querySelector("#lobes");
  lobes.replaceChildren();
  for (const sign of [1, -1]) {
    const color = sign === 1 ? "#ffbf77" : "#b6adf9";
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    const points = [];
    for (let i = 0; i <= 360; i++) {
      const angle = i * Math.PI / 180;
      const r = 100 * Math.max(0, sign * (1 - k + k * Math.cos(angle)));
      points.push([r * Math.sin(angle), -r * Math.cos(angle)].join(","));
    }
    path.setAttribute("d", "M" + points.join(" L") + " Z");
    path.setAttribute("fill", color);
    path.setAttribute("fill-opacity", ".21");
    path.setAttribute("stroke", color);
    path.setAttribute("stroke-width", "1.5");
    lobes.append(path);
  }
});
