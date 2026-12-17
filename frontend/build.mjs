import { build } from "esbuild";
import { readFile, writeFile } from "node:fs/promises";

await build({
  entryPoints: ["main.jsx"],
  minify: true,
  bundle: true,
  outfile: "../static/panel.js",
  define: { "process.env.NODE_ENV": '"production"' },
  legalComments: "eof",
  target: "es2022",
});
const css = await readFile("globals.css", "utf8");
await writeFile(
  "../static/panel.css",
  css.replaceAll("/inter.woff2", "./inter.woff2"),
);
const charts = await readFile("graficas.css", "utf8");
await writeFile("../static/graficas.css", charts);

await build({
  entryPoints: ["campo.jsx"],
  minify: true,
  bundle: true,
  outfile: "../static/campo.js",
  define: { "process.env.NODE_ENV": '"production"' },
  legalComments: "eof",
  target: "es2022",
});
