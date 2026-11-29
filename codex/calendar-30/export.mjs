// Run with the bundled Codex Node runtime. The four editorial CSVs own the data.
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";
import fs from "node:fs/promises";

const folder = path.dirname(fileURLToPath(import.meta.url));
const runtime = path.resolve(path.dirname(process.execPath), "..");
const requireBundled = createRequire(path.join(runtime, "package.json"));
const { Workbook, SpreadsheetFile } = await import(pathToFileURL(requireBundled.resolve("@oai/artifact-tool")));
const config = [
  ["ED", "Everyday Decoded", "Asus", "#68461D", ["07:30", "12:00", "17:00", "20:00"]],
  ["SME", "Self-Made Engineer", "Dell", "#344C5A", ["07:30", "12:00", "19:00"]],
  ["DBT", "Di Belakang Tabir", "Mac", "#005A52", ["12:45", "20:45"]],
  ["KBD", "Kita Buat Dia", "Mac", "#264873", ["12:45", "20:45"]],
];
const output = path.resolve(folder, "../../outputs/01a2205f-c8cf-7071-8183-2eae1b05e27d/Kalendar-30-hari.xlsx");
const python = path.resolve(runtime, "../python/bin/python3");
const workbook = Workbook.create();

for (const [code, page, host, accent, times] of config) {
  const csv = path.join(folder, code + ".csv");
  const records = JSON.parse(execFileSync(python, ["-c",
    "import csv,json,sys;print(json.dumps(list(csv.DictReader(open(sys.argv[1],encoding='utf-8-sig',newline='')))))", csv], { encoding: "utf8" }));
  if (records.length !== 30 * times.length) throw Error("Unexpected row count in " + csv);
  const us = ["ED", "SME"].includes(code);
  const serial = ms => ms / 86400000 + 25569;
  const data = records.map((r, i) => {
    const date = "2026-12-" + String(1 + Math.floor(i / times.length)).padStart(2, "0");
    const slot = i % times.length;
    if (r.date !== date || Number(r.slot) !== slot + 1 || !r.title || !r.format || !r.visual || !r.source || !r.status)
      throw Error("Invalid calendar row in " + csv + " at " + (i + 2));
    const [h, m] = times[slot].split(":").map(Number);
    const midnight = Date.parse(date + "T00:00:00Z");
    const myt = midnight + ((h + (us ? 13 : 0)) * 60 + m) * 60000;
    return [serial(midnight), slot + 1, serial(myt), r.title, r.format, r.visual, r.status, r.source];
  });
  const sh = workbook.worksheets.add(page);
  sh.showGridLines = false;
  const end = records.length + 4;
  sh.getRange("A1:H1").merge();
  sh.getRange("A1").values = [[page + "   /   Disember 2026"]];
  sh.getRange("A1:H1").format = {fill: accent, font: {name: "Aptos", size: 19, bold: true, color: "#FFFFFF"}, rowHeight: 38};
  sh.getRange("A2:H2").merge();
  sh.getRange("A2").values = [[host + "  •  " + times.length + " reel sehari  •  " + records.length + " slot editorial  •  Tarikh " + (us ? "US Eastern" : "Malaysia") + "  •  Waktu MYT ialah sasaran perancangan"]];
  sh.getRange("A2:H2").format = {fill: "#EBF1F3", font: {name: "Aptos", size: 11, color: "#24384A"}, rowHeight: 26};
  sh.getRange("A4:H4").values = [[us ? "Tarikh ET" : "Tarikh MYT", "Slot", "Sasaran MYT", "Tajuk", "Gaya editing", "Aksi dan kamera", "Status editorial", "Asal idea"]];
  sh.getRange("A5:H" + end).values = data;
  const table = sh.tables.add("A4:H" + end, true, "Kalendar" + code);
  table.style = "TableStyleMedium2";
  table.showFilterButton = true;
  const widths = [112, 61, 160, 375, 220, 510, 245, 290];
  widths.forEach((n, i) => {
    const col = String.fromCharCode(65 + i);
    sh.getRange(col+"1:"+col+end).format.columnWidthPx = n;
  });
  sh.getRange("A4:H4").format.rowHeight = 26;
  sh.getRange("A5:A"+end).setNumberFormat("dd mmm yyyy");
  sh.getRange("C5:C"+end).setNumberFormat("dd mmm yyyy hh:mm");
  const body = sh.getRange("A5:H" + end);
  body.format.wrapText = true;
  body.format.verticalAlignment = "center";
  body.format.font.size = 11;
  for (let i = 0; i < data.length; i++) {
    const lines = Math.max(2, ...data[i].slice(3).map((s, j) => Math.ceil(s.length / Math.floor(widths[j+3] / 8))));
    sh.getRange("A" + (i+5) + ":H" + (i+5)).format.rowHeight = 17 * (lines+1);
  }
  sh.freezePanes.freezeRows(4);
  if (process.env.CALENDAR_PREVIEW_DIR) {
    const preview = await workbook.render({sheetName:page, range:"A1:H7", scale:0.8, format:"png"});
    await fs.writeFile(path.join(process.env.CALENDAR_PREVIEW_DIR, code + ".png"), new Uint8Array(await preview.arrayBuffer()));
  }
}
await fs.mkdir(path.dirname(output), {recursive:true});
const tmp = output + "." + process.pid + ".xlsx";
await (await SpreadsheetFile.exportXlsx(workbook)).save(tmp);
await fs.rename(tmp, output);
await fs.rm(tmp + ".inspect.ndjson", {force:true});
console.log(output);
