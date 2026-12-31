// Focus meter, no AI. stdin: "path<TAB>seconds" per line -> prints center, whole-frame and full-resolution sharpness (0-100) per line.
// Full resolution catches clips that look fine small but smeared full screen (digital zoom, heavy compression).
// Fine detail (1 px steps) divided by coarse detail (7 px steps), so dark or low-contrast shots are not punished.
import AVFoundation
import CoreGraphics
var gens: [String: AVAssetImageGenerator] = [:]
func lum(_ path: String, _ t: Double, _ short: Double = 540) -> ([Float], Int, Int)? {
  if gens[path] == nil {
    let g = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: path)))
    g.appliesPreferredTrackTransform = true; g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
    gens = [path: g]
  }
  guard let im = try? gens[path]!.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) else { return nil }
  let k = short / Double(min(im.width, im.height)); let w = Int(Double(im.width)*k), h = Int(Double(im.height)*k)
  var b = [UInt8](repeating: 0, count: w*h)
  let c = CGContext(data: &b, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: 0)!
  c.interpolationQuality = .high; c.draw(im, in: CGRect(x: 0, y: 0, width: w, height: h))
  // light 3x3 smoothing takes out sensor noise
  var f = [Float](repeating: 0, count: w*h)
  for y in 1..<h-1 { for x in 1..<w-1 { let i = y*w+x
    f[i] = (4*Float(b[i]) + 2*(Float(b[i-1])+Float(b[i+1])+Float(b[i-w])+Float(b[i+w])) + Float(b[i-w-1])+Float(b[i-w+1])+Float(b[i+w-1])+Float(b[i+w+1]))/16 } }
  return (f, w, h)
}
func score(_ f: [Float], _ w: Int, _ h: Int, _ x0: Double, _ x1: Double, _ y0: Double, _ y1: Double) -> Float {
  let T = 48; var r: [Float] = []
  var ty = max(8, Int(Double(h)*y0)); while ty+T < min(h-8, Int(Double(h)*y1)) {
    var tx = max(8, Int(Double(w)*x0)); while tx+T < min(w-8, Int(Double(w)*x1)) {
      var a: Float = 0, c: Float = 0
      for y in stride(from: ty, to: ty+T, by: 1) { for x in stride(from: tx, to: tx+T, by: 1) { let i = y*w+x, v = 2*f[i]
        let p = v-f[i-1]-f[i+1], q = v-f[i-w]-f[i+w]; a += p*p+q*q
        let P = v-f[i-7]-f[i+7], Q = v-f[i-7*w]-f[i+7*w]; c += P*P+Q*Q } }
      let n = Float(T*T); r.append(100*(a/n).squareRoot()/((c/n).squareRoot()+4)); tx += T }
    ty += T }
  r.sort(); return r.isEmpty ? 0 : r[Int(Double(r.count-1)*0.9)]
}
while let l = readLine() {
  let p = l.components(separatedBy: "\t"); guard p.count == 2, let t = Double(p[1]), let (f,w,h) = lum(p[0], t), let (F,W,H) = lum(p[0], t, 1080) else { print("-1 -1 -1"); continue }
  print(String(format: "%.1f %.1f %.1f", score(f,w,h,0.22,0.78,0.28,0.78), score(f,w,h,0,1,0,1), score(F,W,H,0,1,0,1)))
}
