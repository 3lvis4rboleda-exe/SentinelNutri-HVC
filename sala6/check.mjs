import { chromium } from "playwright";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || "msedge",
  headless: true,
});
const context = await browser.newContext({
  viewport: { width: 1300, height: 850 },
  reducedMotion: "reduce",
});
const page = await context.newPage();
const failures = [];
page.on("pageerror", (e) => failures.push(String(e)));
page.on("console", (msg) => {
  if (msg.type() === "error") console.log(msg.text().slice(0, 200));
});
const url = "http://127.0.0.1:8066/sala6/";
async function check(name) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  for (const v of violations)
    console.log(
      name,
      v.id,
      v.nodes.length,
      v.nodes[0].target,
      v.nodes[0].failureSummary.slice(0, 300),
    );
  if (violations.length) failures.push(name);
  for (const width of [320, 650, 1300]) {
    await page.setViewportSize({ width, height: 850 });
    if (
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      )
    )
      failures.push(name + " desborde " + width);
  }
  if (process.env.OUT)
    await page.screenshot({ path: process.env.OUT + "/" + name + ".png" });
}
try {
  await page.goto(url);
  await page
    .getByText("Validado en simulación", { exact: true })
    .first()
    .waitFor();
  await check("inicio");
  await page.keyboard.press("Tab");
  await page
    .locator(".history")
    .filter({ hasText: "Validado en simulación" })
    .first()
    .getByRole("button", { name: "Consultar" })
    .click();
  await page
    .getByText("63 de 63 productos", { exact: false })
    .first()
    .waitFor();
  await page.locator(".react-flow__node.activity").first().waitFor();
  for (const i of [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]) {
    await page.locator("nav button").nth(i).click();
    if (i >= 6)
      await page
        .locator(".react-flow__node.activity:visible")
        .first()
        .waitFor();
    await page.waitForTimeout(220);
    await check("etapa" + i);
  }
  await page.getByRole("button", { name: "Historial" }).click();
  await page
    .locator(".history")
    .filter({ hasText: "Validación pendiente" })
    .first()
    .getByRole("button", { name: "Reproducir" })
    .click();
  await page.getByText("Ver cierre").click();
  await page.getByText(/Persisten observaciones/).waitFor();
  await page.getByText(/62 de 63 productos/).waitFor();
  assert.deepEqual(failures, []);
  console.log("Recorrido completo");
} finally {
  await browser.close();
}
