import AppKit
let args = CommandLine.arguments
let dir = args[1], out = args[2]
let cols = Int(args[3]) ?? 6
let files = (try! FileManager.default.contentsOfDirectory(atPath: dir)).filter{$0.hasSuffix(".png")}.sorted()
let cw: CGFloat = 200, ch: CGFloat = 356
let rows = (files.count + cols - 1) / cols
let W = cw * CGFloat(cols), H = ch * CGFloat(rows)
let img = NSImage(size: NSSize(width: W, height: H))
img.lockFocus()
NSColor.black.setFill(); NSRect(x:0,y:0,width:W,height:H).fill()
for (i,f) in files.enumerated() {
  guard let im = NSImage(contentsOfFile: dir + "/" + f) else { continue }
  let c = i % cols, r = i / cols
  let x = CGFloat(c)*cw, y = H - CGFloat(r+1)*ch
  let s = min((cw-4)/im.size.width, (ch-4)/im.size.height)
  let w = im.size.width*s, h = im.size.height*s
  im.draw(in: NSRect(x: x+(cw-w)/2, y: y+(ch-h)/2, width: w, height: h))
  let label = (f as NSString).deletingPathExtension as NSString
  let attrs: [NSAttributedString.Key: Any] = [.font: NSFont.boldSystemFont(ofSize: 30), .foregroundColor: NSColor.yellow, .backgroundColor: NSColor.black]
  label.draw(at: NSPoint(x: x+6, y: y+ch-42), withAttributes: attrs)
}
img.unlockFocus()
let rep = NSBitmapImageRep(data: img.tiffRepresentation!)!
try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.7])!.write(to: URL(fileURLWithPath: out))
