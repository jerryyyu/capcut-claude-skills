import Speech
import AVFoundation
import Foundation
@main struct M { static func main() async throws {
  let loc = Locale(identifier:"en-US")
  let tr = SpeechTranscriber(locale: loc, transcriptionOptions: [], reportingOptions: [], attributeOptions: [.audioTimeRange])
  if let r = try await AssetInventory.assetInstallationRequest(supporting:[tr]) { FileHandle.standardError.write("installing model\n".data(using:.utf8)!); try await r.downloadAndInstall() }
  for p in CommandLine.arguments.dropFirst() {
    let t = SpeechTranscriber(locale: loc, transcriptionOptions: [], reportingOptions: [], attributeOptions: [.audioTimeRange])
    let an = SpeechAnalyzer(modules:[t])
    let f = try AVAudioFile(forReading: URL(fileURLWithPath:p))
    let task = Task { () -> [String] in var o:[String]=[]; for try await r in t.results { for run in r.text.runs { if let tm = run.audioTimeRange { o.append(String(format:"%.2f\t%.2f\t%@",tm.start.seconds,tm.end.seconds,String(r.text[run.range].characters))) } } }; return o }
    if let e = try await an.analyzeSequence(from:f) { try await an.finalizeAndFinish(through:e) } else { await an.cancelAndFinishNow() }
    print("#FILE \(p)"); for l in try await task.value { print(l) }
  } } }
