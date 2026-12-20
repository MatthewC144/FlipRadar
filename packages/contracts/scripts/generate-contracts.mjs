import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const schema = JSON.parse(
  await readFile(resolve(root, "schema/api.schema.json"), "utf8"),
);
const check = process.argv.includes("--check");

function literal(value, language) {
  if (language === "py") {
    if (value === true) return "True";
    if (value === false) return "False";
    if (value === null) return "None";
  }
  return JSON.stringify(value);
}

function tsType(node) {
  if (node.$ref) return node.$ref.split("/").at(-1);
  if ("const" in node) return literal(node.const, "ts");
  if (node.enum) return node.enum.map((value) => literal(value, "ts")).join(" | ");
  if (node.anyOf) return node.anyOf.map(tsType).join(" | ");
  if (Array.isArray(node.type)) return node.type.map((type) => tsType({ type })).join(" | ");
  if (node.type === "array") return `Array<${tsType(node.items)}>`;
  if (node.type === "object") return "Record<string, string | number | boolean>";
  return { string: "string", number: "number", integer: "number", boolean: "boolean", null: "null" }[node.type] ?? "unknown";
}

function pyType(node) {
  const constraints = [];
  for (const [key, param] of Object.entries({
    minLength: "min_length", maxLength: "max_length", minimum: "ge",
    maximum: "le", pattern: "pattern",
  })) {
    if (node[key] !== undefined) constraints.push(param + "=" + JSON.stringify(node[key]));
  }
  const type = pyBaseType(node);
  return constraints.length
    ? "Annotated[" + type + ", Field(" + constraints.join(", ") + ")]"
    : type;
}

function pyBaseType(node) {
  if (node.$ref) return node.$ref.split("/").at(-1);
  if ("const" in node) return `Literal[${literal(node.const, "py")}]`;
  if (node.enum) return `Literal[${node.enum.map((value) => literal(value, "py")).join(", ")}]`;
  if (node.anyOf) return node.anyOf.map(pyType).join(" | ");
  if (Array.isArray(node.type)) return node.type.map((type) => pyType({ type })).join(" | ");
  if (node.type === "array") return `list[${pyType(node.items)}]`;
  if (node.type === "object") return "dict[str, str | int | float | bool]";
  return { string: "str", number: "float", integer: "int", boolean: "bool", null: "None" }[node.type] ?? "object";
}

const banner = "// Generated from schema/api.schema.json. Do not edit.\n\n";
let ts = banner;
let py = '"""Generated from schema/api.schema.json. Do not edit."""\n\nfrom __future__ import annotations\n\nfrom typing import Annotated, Literal\nfrom pydantic import BaseModel, ConfigDict, Field\n\n';

for (const [name, definition] of Object.entries(schema.$defs)) {
  if (definition.type !== "object") continue;
  const required = new Set(definition.required ?? []);
  ts += `export interface ${name} {\n`;
  py += `class ${name}(BaseModel):\n    model_config = ConfigDict(extra="forbid")\n`;
  const properties = Object.entries(definition.properties ?? {});
  if (properties.length === 0) py += "    pass\n";
  for (const [propertyName, property] of properties) {
    ts += `  ${propertyName}${required.has(propertyName) ? "" : "?"}: ${tsType(property)};\n`;
    const optional = !required.has(propertyName);
    const propertyType = pyType(property);
    const optionalType = optional && !propertyType.includes("None")
      ? `${propertyType} | None`
      : propertyType;
    py += `    ${propertyName}: ${optionalType}${optional ? " = None" : ""}\n`;
  }
  ts += "}\n\n";
  py += "\n";
}

py += `__all__ = [${Object.keys(schema.$defs).map((name) => JSON.stringify(name)).join(", ")}]\n`;

const outputs = [
  [resolve(root, "generated/typescript/contracts.ts"), ts],
  [resolve(root, "generated/python/flipradar_contracts/__init__.py"), py],
];

let drift = false;
for (const [path, content] of outputs) {
  let existing = "";
  try {
    existing = await readFile(path, "utf8");
  } catch {}
  if (check) {
    if (existing !== content) {
      console.error(`generated contract drift: ${path}`);
      drift = true;
    }
  } else {
    await mkdir(dirname(path), { recursive: true });
    await writeFile(path, content);
  }
}
if (drift) process.exit(1);
