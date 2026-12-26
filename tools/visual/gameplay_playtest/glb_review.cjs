"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const VALIDATOR_VERSION = "2.0.0-dev.3.10";
const MAX_BYTES = 64 * 1024 * 1024;

function sha256(bytes) {
  return crypto.createHash("sha256").update(bytes).digest("hex");
}

function readGlb(file) {
  const size = fs.statSync(file).size;
  if (size < 20 || size > MAX_BYTES) throw Error("GLB must be 20 bytes to 64 MiB");
  const bytes = fs.readFileSync(file);
  if (bytes.toString("ascii", 0, 4) !== "glTF" || bytes.readUInt32LE(4) !== 2 ||
      bytes.readUInt32LE(8) !== bytes.length || bytes.toString("ascii", 16, 20) !== "JSON" ||
      bytes.readUInt32LE(12) > bytes.length - 20) throw Error("Invalid GLB v2 header");
  return {bytes, document: JSON.parse(bytes.toString("utf8", 20, 20 + bytes.readUInt32LE(12)))};
}

function projectChecks(document, role, requiredClips) {
  const errors = [];
  if (!document.meshes?.length || !document.nodes?.length) errors.push("No readable mesh nodes");
  if ([...(document.buffers ?? []), ...(document.images ?? [])].some(item => "uri" in item)) {
    errors.push("Use embedded GLB buffers and images");
  }
  if (role === "character") {
    if (!document.skins?.some(skin => skin.joints?.length)) errors.push("Missing skeleton joints");
    if (requiredClips.length === 0) errors.push("Specify required animation clips");
    const names = new Set((document.animations ?? []).map(clip => clip.name));
    for (const clip of requiredClips) {
      if (!names.has(clip)) errors.push("Missing animation clip: " + clip);
    }
  }
  return errors;
}

function meshBounds(document) {
  const minimum = [Infinity, Infinity, Infinity];
  const maximum = [-Infinity, -Infinity, -Infinity];
  for (const mesh of document.meshes ?? []) {
    for (const primitive of mesh.primitives ?? []) {
      const accessor = document.accessors?.[primitive.attributes?.POSITION];
      if (!accessor?.min?.every(Number.isFinite) || !accessor?.max?.every(Number.isFinite)) continue;
      for (let axis = 0; axis < 3; axis++) {
        minimum[axis] = Math.min(minimum[axis], accessor.min[axis]);
        maximum[axis] = Math.max(maximum[axis], accessor.max[axis]);
      }
    }
  }
  return minimum.every(Number.isFinite) && maximum.every(Number.isFinite)
    ? {min: minimum, max: maximum}
    : null;
}

async function inspect(file, role, clips, validator) {
  const {bytes, document} = readGlb(file);
  const validation = await validator.validateBytes(new Uint8Array(bytes), {uri: path.basename(file), maxIssues: 0});
  if (validation.validatorVersion !== VALIDATOR_VERSION) throw Error("Unexpected validator version");
  const groups = {};
  for (const issue of validation.issues.messages) {
    const key = issue.code;
    groups[key] ??= {severity: issue.severity, count: 0, example: issue.pointer ?? ""};
    groups[key].count++;
  }
  const errors = projectChecks(document, role, clips);
  const info = validation.info ?? {};
  return {
    schema: 1,
    role,
    sha256: sha256(bytes),
    bytes: bytes.length,
    validator_version: validation.validatorVersion,
    format: {
      errors: validation.issues.numErrors,
      warnings: validation.issues.numWarnings,
      info: validation.issues.numInfos,
      diagnostics: groups,
    },
    project_errors: errors,
    inventory: {
      meshes: document.meshes?.length ?? 0,
      triangles: info.totalTriangleCount ?? 0,
      draw_calls_in_asset: info.drawCallCount ?? 0,
      materials: document.materials?.length ?? 0,
      mesh_space_bounds_m: meshBounds(document),
      image_bytes: (document.images ?? []).reduce((size, image) =>
        size + (document.bufferViews?.[image.bufferView]?.byteLength ?? 0), 0),
      skins: (document.skins ?? []).map(skin => skin.joints.length),
      clips: (document.animations ?? []).map(clip => clip.name ?? ""),
    },
    pass: errors.length === 0 && validation.issues.numErrors === 0,
  };
}

async function main(args) {
  const [file, role, ...clips] = args;
  if (!file || !["scene", "character"].includes(role)) {
    throw Error("Usage: node glb_review.cjs FILE.glb scene|character [REQUIRED_CLIP...]");
  }
  const result = await inspect(file, role, clips, require("gltf-validator"));
  console.log(JSON.stringify(result, null, 2));
  process.exitCode = result.pass ? 0 : 1;
}

if (require.main === module) {
  main(process.argv.slice(2)).catch(error => {
    console.error(error.message);
    process.exitCode = 2;
  });
}
module.exports = {readGlb, projectChecks};
