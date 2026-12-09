import proj4 from "proj4";
const UTM = "+proj=utm +zone=44 +datum=WGS84 +units=m +no_defs";
export const project = (lon: number, lat: number) =>
  proj4("EPSG:4326", UTM, [lon, lat]);
export const unproject = (x: number, y: number) =>
  proj4(UTM, "EPSG:4326", [x, y]);
