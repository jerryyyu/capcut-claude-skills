import AVFoundation
import Vision
// shake <file> <from> <to> : per-frame global shift (px at 1920 wide) via Vision registration
let a=CommandLine.arguments; let f=Double(a[2])!, t=Double(a[3])!
let asset=AVURLAsset(url:URL(fileURLWithPath:a[1])); let tr=asset.tracks(withMediaType:.video)[0]
let rd=try! AVAssetReader(asset:asset); rd.timeRange=CMTimeRange(start:CMTime(seconds:f,preferredTimescale:60000),end:CMTime(seconds:t,preferredTimescale:60000))
let o=AVAssetReaderTrackOutput(track:tr,outputSettings:[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA,kCVPixelBufferWidthKey as String:960,kCVPixelBufferHeightKey as String:540]); rd.add(o); rd.startReading()
var prev:CVPixelBuffer?=nil
while let sb=o.copyNextSampleBuffer(){ guard let pb=CMSampleBufferGetImageBuffer(sb) else{continue}
 let ts=CMSampleBufferGetPresentationTimeStamp(sb).seconds
 if let p=prev{ let r=VNTranslationalImageRegistrationRequest(targetedCVPixelBuffer:pb); try? VNImageRequestHandler(cvPixelBuffer:p).perform([r])
  if let x=r.results?.first as? VNImageTranslationAlignmentObservation{ print(String(format:"%.3f %.1f %.1f",ts,x.alignmentTransform.tx*2,x.alignmentTransform.ty*2)) } }
 prev=pb }
