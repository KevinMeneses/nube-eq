import CoreGraphics
// winat X Y -> pid y nombre de la ventana normal (capa 0) más arriba en ese punto
// winid PID  -> id de la ventana de Nube EQ de ese pid
let a = CommandLine.arguments
let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String: Any]]
if a[1] == "winid" {
  let pid = Int(a[2])!
  for w in list where (w["kCGWindowOwnerPID"] as? Int) == pid && ((w["kCGWindowName"] as? String) ?? "").contains("Nube EQ") {
    let b = w["kCGWindowBounds"] as! [String: Any]; print(w["kCGWindowNumber"]!, b["X"]!, b["Y"]!); break }
} else {
  let x = Double(a[1])!, y = Double(a[2])!
  for w in list where (w["kCGWindowLayer"] as? Int) == 0 {
    let b = w["kCGWindowBounds"] as! [String: Any]
    let bx = b["X"] as! Double, by = b["Y"] as! Double, bw = b["Width"] as! Double, bh = b["Height"] as! Double
    if x >= bx && x < bx + bw && y >= by && y < by + bh { print(w["kCGWindowOwnerPID"]!, w["kCGWindowName"] ?? "-"); break }
  }
}
