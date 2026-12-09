import * as T from "three";
/** Lossless final-mesh indexing after face normals/colors have been computed.
 * Hash collisions are checked against every original Float32 bit pattern.
 * Distinct normals, colors, signed zero and geographic positions stay distinct.
 */
export function exactIndex(geometry: T.BufferGeometry) {
  if (geometry.index || Object.keys(geometry.morphAttributes).length) return;
  const entries = Object.entries(geometry.attributes).sort(([a], [b]) =>
    a.localeCompare(b),
  );
  if (
    !entries.length ||
    entries.some(
      ([, a]) =>
        !(a instanceof T.BufferAttribute) || !(a.array instanceof Float32Array),
    )
  )
    return;
  const attributes = entries.map(([name, a]) => {
    const attribute = a as T.BufferAttribute;
    return {
      name,
      attribute,
      bits: new Uint32Array(
        attribute.array.buffer,
        attribute.array.byteOffset,
        attribute.array.length,
      ),
    };
  });
  const count = attributes[0].attribute.count;
  if (attributes.some(({ attribute }) => attribute.count !== count))
    throw Error("Mismatched vertex attribute counts");
  const buckets = new Map<number, number[]>(),
    unique: number[] = [];
  const indices = new Uint32Array(count);
  for (let vertex = 0; vertex < count; vertex++) {
    let hash = 2166136261;
    for (const { attribute, bits } of attributes)
      for (let axis = 0; axis < attribute.itemSize; axis++)
        hash = Math.imul(
          hash ^ bits[vertex * attribute.itemSize + axis],
          16777619,
        );
    const bucket = buckets.get(hash);
    let match: number | undefined;
    if (bucket)
      for (const other of bucket) {
        let equal = true;
        for (const { attribute, bits } of attributes) {
          for (let axis = 0; axis < attribute.itemSize; axis++)
            if (
              bits[vertex * attribute.itemSize + axis] !==
              bits[other * attribute.itemSize + axis]
            ) {
              equal = false;
              break;
            }
          if (!equal) break;
        }
        if (equal) {
          match = other;
          break;
        }
      }
    if (match !== undefined) indices[vertex] = indices[match];
    else {
      indices[vertex] = unique.length;
      unique.push(vertex);
      if (bucket) bucket.push(vertex);
      else buckets.set(hash, [vertex]);
    }
  }
  // Skip meshes where the index buffer would cost more memory than it saves.
  const stride = attributes.reduce(
    (n, { attribute }) => n + attribute.itemSize * 4,
    0,
  );
  const indexBytes = count * (unique.length <= 65535 ? 2 : 4);
  if (unique.length * stride + indexBytes >= count * stride) return;
  for (const { name, attribute, bits } of attributes) {
    const values = new Float32Array(unique.length * attribute.itemSize);
    const outputBits = new Uint32Array(values.buffer);
    for (let i = 0; i < unique.length; i++)
      for (let axis = 0; axis < attribute.itemSize; axis++)
        outputBits[i * attribute.itemSize + axis] =
          bits[unique[i] * attribute.itemSize + axis];
    const replacement = new T.BufferAttribute(
      values,
      attribute.itemSize,
      attribute.normalized,
    );
    replacement.setUsage(attribute.usage);
    geometry.setAttribute(name, replacement);
  }
  geometry.setIndex(
    new T.BufferAttribute(
      unique.length <= 65535 ? new Uint16Array(indices) : indices,
      1,
    ),
  );
}
