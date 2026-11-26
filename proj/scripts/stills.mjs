// Linux stills renderer: node scripts/stills.mjs <outPrefix> <frame,frame,...> [scale] [compId]
// Uses the npm-shipped Chromium (@sparticuz/chromium) with SwiftShader; bundles once per run.
import fs from "node:fs";
import path from "node:path";
process.env.TEMP = process.env.TMP = "/home/user/claude-animated-shorts/remotion-tmp";
fs.mkdirSync(process.env.TEMP, { recursive: true });
const chromium = (await import("@sparticuz/chromium")).default;
const browserExecutable = await chromium.executablePath();
process.env.LD_LIBRARY_PATH = ["/tmp/al2023/lib", process.env.LD_LIBRARY_PATH].filter(Boolean).join(":");
process.env.FONTCONFIG_PATH = "/tmp/fonts";
const { bundle } = await import("@remotion/bundler");
const { renderStill, selectComposition } = await import("@remotion/renderer");
const [prefix, frames, scale = "0.5", compId = "CuringShort", entry = "src/index.ts"] = process.argv.slice(2);
const chromiumOptions = { gl: "swangle", enableMultiProcessOnLinux: true };
const serveUrl = await bundle({ entryPoint: path.resolve(entry), publicDir: path.resolve("public") });
const composition = await selectComposition({ serveUrl, id: compId, browserExecutable, chromiumOptions });
const onBrowserLog = (l) => { if (l.type === "error" || l.type === "warning") console.log(`[${l.type}]`, l.text.slice(0, 300)); };
for (const f of frames.split(",").map(Number)) {
  const t0 = Date.now();
  await renderStill({ composition, serveUrl, frame: f, output: `${prefix}${f}.jpg`, imageFormat: "jpeg", jpegQuality: 88, scale: Number(scale),
    browserExecutable, chromiumOptions, timeoutInMilliseconds: 600000, onBrowserLog,
    inputProps: process.env.INPUT_PROPS ? JSON.parse(process.env.INPUT_PROPS) : {} });
  console.log("still", f, ((Date.now() - t0) / 1000).toFixed(1) + "s");
}
