// Renders a Matter QR payload ("MT:...") as a PNG:
//   node qr.js <node_modules dir> <payload> <output.png>
// Large modules and a wide quiet zone, so that a phone camera or an app's
// "scan from gallery" decodes it reliably.
import { createRequire } from "node:module";

const [modules, payload, output] = process.argv.slice(2);
if (!modules || !payload || !output) {
    console.error("usage: node qr.js <node_modules dir> <payload> <output.png>");
    process.exit(2);
}
const QRCode = createRequire(`${modules}/`)("qrcode");
await QRCode.toFile(output, payload, { errorCorrectionLevel: "M", margin: 4, scale: 16 });
console.log(output);
