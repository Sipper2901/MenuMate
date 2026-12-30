/* Fejl, som eslint ikke ser. Filen er ens i alle syv apps.
 *
 * 1. Kald med for mange eller for få argumenter, ukendte navne og det samme navn to gange (TypeScript).
 * 2. Felter, siden læser, men som ingen skriver: ikke serveren, ikke siden selv og ikke browseren.
 *
 *     node .github/lint/check.mjs <mappe med .js> <mappe med .py>
 */
import fs from "node:fs";
import path from "node:path";
import ts from "typescript";

const [web, server] = process.argv.slice(2);
const files = (dir, end) => fs.readdirSync(dir, { recursive: true }).filter((f) => f.endsWith(end)).map((f) => path.join(dir, f));
const code = files(web, ".js").filter((f) => !/\.min\.|vendor/.test(f));
// Home Assistants egne felter og dem fra pakker, der ikke er skrevet her
const FROM = new Set("hass callWS callApi callService sendMessagePromise subscribeMessage subscribeEvents fetchWithAuth hassUrl entity_id entity_ids friendly_name device_class state_class unit_of_measurement last_changed last_updated entity_picture supported_features user_id is_admin is_owner themes darkMode locale time_format first_weekday loadCardHelpers createCardElement customCards BarcodeDetector rawValue rgb_color hs_color color_temp_kelvin brightness config_entry_id area_id device_id floor_id translation_key hidden_by disabled_by areas devices entities floors panels config components currency language states services connection socket commands auth accessToken access_token haptic time_zone serial_number entity_category name_by_user unit_system calibration_points temperature_entity_id isPanel dockedSidebar webkitAudioContext detect hasBarCodeScanner fireMessage diffuseFactor diffuseTexture glossinessFactor charger charger_position lc lu formatEntityState media_title target_temp_step max_temp min_temp ROOMMATE_THINGS".split(" "));

const program = ts.createProgram(code, { allowJs: true, checkJs: true, noEmit: true, skipLibCheck: true, target: ts.ScriptTarget.ESNext, module: ts.ModuleKind.ESNext, moduleResolution: ts.ModuleResolutionKind.Bundler, lib: ["lib.esnext.d.ts", "lib.dom.d.ts", "lib.dom.iterable.d.ts"] });
const bad = [];
const at = (file, pos) => { const p = file.getLineAndCharacterOfPosition(pos); return `${path.relative(".", file.fileName)}:${p.line + 1}:${p.character + 1}`; };

// 2554 antal argumenter, 2555 mindst så mange, 2304/2552 ukendt navn, 2349 ikke en funktion, 2448/2454 brugt for tidligt, 2300/1117/2393 to gange, 2801/2774 altid sandt
const CODES = new Set([2554, 2555, 2304, 2552, 2349, 2448, 2454, 2300, 1117, 2393, 2801, 2774]);
// En funktion, der først får sit indhold senere (this.onSave = null), ser for TypeScript ud, som om den ingen argumenter tager
const SKIP = /BarcodeDetector|Expected 0(-1)? arguments, but got/;
for (const d of program.getSemanticDiagnostics().concat(program.getSyntacticDiagnostics())) {
  const text = ts.flattenDiagnosticMessageText(d.messageText, " ");
  if (d.file && CODES.has(d.code) && !SKIP.test(text)) bad.push(`${at(d.file, d.start)} ${text}`);
}

const known = new Set(FROM);
const words = (file) => (fs.readFileSync(file, "utf8").match(/[A-Za-z_]\w*/g) || []).forEach((w) => known.add(w));
for (const file of files(server, ".py").concat(files(server, ".json"))) words(file);
// Kortets indstillinger står i vejledningen, og three.js har sine egne felter
if (fs.existsSync("README.md")) words("README.md");
for (const dir of ["src", "examples/jsm"].map((d) => `node_modules/three/${d}`)) if (fs.existsSync(dir)) for (const file of files(dir, ".js")) words(file);
const read = [];
// En funktion eller et navn yderst i en fil bliver læst som et felt, når den er hentet med import * as
const TOP = (n) => (ts.isFunctionDeclaration(n) || ts.isClassDeclaration(n) || ts.isVariableDeclaration(n)) && n.name && ts.isIdentifier(n.name) && (n.parent.kind === ts.SyntaxKind.SourceFile || n.parent.parent?.parent?.kind === ts.SyntaxKind.SourceFile || n.getSourceFile().isDeclarationFile);
const name = (n) => n && (ts.isIdentifier(n) || ts.isStringLiteral(n) || ts.isPrivateIdentifier(n)) && n.text;
for (const file of program.getSourceFiles()) {
  const ours = !file.isDeclarationFile;
  const walk = (n) => {
    const writes = ts.isPropertyAccessExpression(n) && ts.isBinaryExpression(n.parent) && n.parent.left === n && n.parent.operatorToken.kind >= ts.SyntaxKind.FirstAssignment && n.parent.operatorToken.kind <= ts.SyntaxKind.LastAssignment;
    if (writes || ts.isPropertyAssignment(n) || ts.isShorthandPropertyAssignment(n) || ts.isMethodDeclaration(n) || ts.isPropertyDeclaration(n) || ts.isGetAccessor(n) || ts.isSetAccessor(n) || ts.isPropertySignature(n) || ts.isMethodSignature(n) || TOP(n)) known.add(name(n.name));
    else if (ours && ts.isPropertyAccessExpression(n)) read.push([file, n.name]);
    // name="felt" og data-felt="…" i den HTML, siden laver, og Object.fromEntries over en liste med ord
    if (ours && (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n) || ts.isTemplateHead(n) || ts.isTemplateMiddle(n) || ts.isTemplateTail(n))) {
      for (const m of n.text.matchAll(/data-([a-z-]+)/g)) known.add(m[1].replace(/-(\w)/g, (_, c) => c.toUpperCase()));
      if (/^\w+$/.test(n.text)) known.add(n.text);
      for (const m of n.text.matchAll(/(?:name|data-input)="(\w+)"/g)) known.add(m[1]);
    }
    ts.forEachChild(n, walk);
  };
  walk(file);
}
for (const [file, n] of read) if (!known.has(n.text)) bad.push(`${at(file, n.getStart())} ingen skriver feltet "${n.text}"`);

console.log(bad.join("\n") || `${code.length} filer: ingen fejl`);
process.exit(bad.length ? 1 : 0);
