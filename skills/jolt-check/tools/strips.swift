import AVFoundation
import AppKit
// strips <rows.json> <out.jpg> : one row per item {label, path, times:[s]}, frames left to right
let a = CommandLine.arguments
let rows = try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: a[1]))) as! [[String: Any]]
let cw = 400, ch = 225, lh = 34, cols = rows.map { ($0["times"] as! [Double]).count }.max() ?? 1
let W = cw * cols, H = (ch + lh) * rows.count
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
NSColor.black.setFill(); NSRect(x: 0, y: 0, width: W, height: H).fill()
for (i, r) in rows.enumerated() {
  let top = H - i * (ch + lh)
  (r["label"] as! String as NSString).draw(at: NSPoint(x: 8, y: top - lh + 5), withAttributes: [.font: NSFont.boldSystemFont(ofSize: 20), .foregroundColor: NSColor.yellow])
  let g = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: r["path"] as! String)))
  g.appliesPreferredTrackTransform = true; g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
  g.maximumSize = CGSize(width: 800, height: 800)
  for (j, t) in (r["times"] as! [Double]).enumerated() {
    guard let cg = try? g.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) else { continue }
    let s = min(Double(cw - 4) / Double(cg.width), Double(ch) / Double(cg.height)), w = Double(cg.width) * s, h = Double(cg.height) * s
    NSImage(cgImage: cg, size: .zero).draw(in: NSRect(x: Double(j * cw) + (Double(cw) - w) / 2, y: Double(top - lh - ch) + (Double(ch) - h) / 2, width: w, height: h))
  }
}
try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.8])!.write(to: URL(fileURLWithPath: a[2]))
