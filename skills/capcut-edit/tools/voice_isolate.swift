// voice_isolate in out.wav [wet% = 100]: removes steady background (fan, AC) with Apple's on-device voice isolation. Same length and timing.
import AVFoundation
import AudioToolbox
let a = CommandLine.arguments; let wet = a.count > 3 ? Float(a[3])! : 100
let f = try AVAudioFile(forReading: URL(fileURLWithPath: a[1])); let fmt = f.processingFormat; let N = AVAudioFrameCount(f.length)
let src = AVAudioPCMBuffer(pcmFormat: fmt, frameCapacity: N)!; try f.read(into: src)
let e = AVAudioEngine(), p = AVAudioPlayerNode()
let u = AVAudioUnitEffect(audioComponentDescription: AudioComponentDescription(componentType: kAudioUnitType_Effect, componentSubType: kAudioUnitSubType_AUSoundIsolation, componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0))
e.attach(p); e.attach(u); e.connect(p, to: u, format: fmt); e.connect(u, to: e.mainMixerNode, format: fmt)
AudioUnitSetParameter(u.audioUnit, AudioUnitParameterID(kAUSoundIsolationParam_WetDryMixPercent), kAudioUnitScope_Global, 0, wet, 0)
AudioUnitSetParameter(u.audioUnit, AudioUnitParameterID(kAUSoundIsolationParam_SoundToIsolate), kAudioUnitScope_Global, 0, Float(kAUSoundIsolationSoundType_Voice), 0)
try e.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 4096); try e.start()
let pad = AVAudioPCMBuffer(pcmFormat: fmt, frameCapacity: AVAudioFrameCount(fmt.sampleRate))!; pad.frameLength = pad.frameCapacity
p.scheduleBuffer(src); p.scheduleBuffer(pad); p.play()
let lat = Int(u.auAudioUnit.latency * fmt.sampleRate); var skip = lat, left = Int(N)
FileHandle.standardError.write("latency \(lat) frames at \(fmt.sampleRate)\n".data(using: .utf8)!)
var o: AVAudioFile! = try AVAudioFile(forWriting: URL(fileURLWithPath: a[2]), settings: [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: fmt.sampleRate, AVNumberOfChannelsKey: fmt.channelCount, AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false], commonFormat: .pcmFormatFloat32, interleaved: false)
let b = AVAudioPCMBuffer(pcmFormat: e.manualRenderingFormat, frameCapacity: 4096)!
while left > 0 {
  guard try e.renderOffline(4096, to: b) == .success else { fatalError("render failed") }
  let n = Int(b.frameLength); if n == 0 { break }; let s = min(skip, n); skip -= s; let k = min(n - s, left); if k <= 0 { continue }
  let c = AVAudioPCMBuffer(pcmFormat: fmt, frameCapacity: AVAudioFrameCount(k))!; c.frameLength = AVAudioFrameCount(k)
  for ch in 0..<Int(fmt.channelCount) { memcpy(c.floatChannelData![ch], b.floatChannelData![ch] + s, k * 4) }
  try o.write(from: c); left -= k
}
o = nil   // closes the file (writes the WAV header)
