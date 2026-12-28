import SwiftUI
import AppKit
import LocalAuthentication

struct Guest: Codable, Identifiable, Equatable {
    let id, alias, updated: String
    let active: Bool
    var date: String {
        let f = ISO8601DateFormatter()
        f.formatOptions = [.withInternetDateTime,.withFractionalSeconds]
        guard let d = f.date(from: updated) else {return "—"}
        let format = DateFormatter()
        format.locale = Locale(identifier:"es_ES")
        format.dateFormat = "d MMM yyyy · HH:mm"
        return format.string(from:d)
    }
}
enum Action: String {
    case list, create, rename, rotate, revoke
}
struct Request: Encodable {
    let op: String
    var alias: String?
    var user: Guest?
}
struct Reply: Decodable {
    var users: [Guest]?
    var token: String?
    var error: String?
}

enum LocalRegistry {
    static func send(_ request: Request) async -> Reply {
        await Task.detached {
            let failure = Reply(error: "No se pudo confirmar la operación. Actualiza la lista antes de continuar.")
            guard let script = Bundle.main.path(forResource: "panel", ofType: "py") else {return failure}
            let proc = Process(), input = Pipe(), output = Pipe()
            proc.executableURL = URL(fileURLWithPath:"/usr/bin/python3")
            proc.arguments = ["-I","-B","-S",script]
            proc.environment = ["PATH":"/usr/bin:/bin", "LC_CTYPE":"UTF-8",
                                "HOME":FileManager.default.homeDirectoryForCurrentUser.path]
            proc.standardInput = input
            proc.standardOutput = output
            proc.standardError = FileHandle.nullDevice
            do {
                let body = try JSONEncoder().encode(request)
                try proc.run()
                try input.fileHandleForWriting.write(contentsOf:body)
                try input.fileHandleForWriting.close()
                let result = output.fileHandleForReading.readDataToEndOfFile()
                proc.waitUntilExit()
                guard proc.terminationStatus == 0 else {return failure}
                return try JSONDecoder().decode(Reply.self, from:result)
            } catch {
                try? input.fileHandleForWriting.close()
                return failure
            }
        }.value
    }
}

enum Filter: String, CaseIterable {
    case all = "Todos", active = "Activos", revoked = "Revocados"
    var symbol: String {
        switch self {case .all: return "person.2"; case .active: return "checkmark.circle"; case .revoked: return "minus.circle"}
    }
    func accepts(_ user: Guest) -> Bool {self == .all || (self == .active) == user.active}
}

@MainActor final class Panel: ObservableObject {
    var events: Any?
    @Published var discard = false
    @Published var open = false
    @Published var busy = false
    @Published var ready = false
    @Published var users = [Guest]()
    @Published var filter = Filter.all
    @Published var query = ""
    @Published var alert = ""
    @Published var info = ""
    @Published var sheet = false
    @Published var action = Action.create
    @Published var selected: Guest?
    @Published var name = ""
    @Published var issued = false
    @Published var copied = false
    @Published var showToken = false
    @Published private(set) var token = ""
    private var clipboardVersion: Int?
    private var clearAt = Date.distantFuture
    private var lastUse = Date()
    private var session = UUID()
    private var auth: LAContext?
    private var notification = UUID()
    var filtered: [Guest] {
        let q = query.trimmingCharacters(in:.whitespacesAndNewlines)
        return users.filter { filter.accepts($0) && (q.isEmpty || $0.alias.localizedStandardContains(q)) }
    }
    func unlock() {
        guard !busy && !open else {return}
        let context = LAContext()
        auth = context
        alert = ""
        guard context.canEvaluatePolicy(.deviceOwnerAuthentication, error:nil) else {
            alert = "Activa la contraseña de tu cuenta de macOS para desbloquear el panel."
            return
        }
        let current = session
        busy = true
        context.evaluatePolicy(.deviceOwnerAuthentication, localizedReason:"Gestionar los accesos a Gemma Chat en este Mac") { success, _ in
            Task { @MainActor in
                guard current == self.session else {return}
                self.auth = nil
                self.busy = false
                if success {
                    self.lastUse = Date()
                    self.open = true
                    self.refresh()
                } else {
                    self.alert = "El panel sigue bloqueado. Puedes volver a intentarlo."
                }
            }
        }
    }
    func tick() {
        if Date() >= clearAt {clearClipboard()}
        if open && Date().timeIntervalSince(lastUse) >= 300 {lock()}
    }
    func activity() {if open {lastUse = Date()}}
    func lock() {
        session = UUID()
        auth?.invalidate()
        auth = nil
        open = false
        busy = false
        ready = false
        dismiss()
        clearClipboard()
        info = ""
        users = []
        filter = .all
        query = ""
    }
    func refresh() {
        guard open && !busy else {return}
        let current = session
        busy = true
        alert = ""
        Task {
            let result = await LocalRegistry.send(Request(op:"list"))
            guard current == session else {return}
            busy = false
            ready = result.users != nil
            users = (result.users ?? []).sorted {$0.alias.localizedStandardCompare($1.alias) == .orderedAscending}
            if !ready {alert = result.error ?? "No se pudo leer el registro."}
        }
    }
    func edit(_ op: Action, _ guest: Guest? = nil) {
        guard open && ready && !busy else {return}
        alert = ""
        selected = guest
        action = op
        name = guest?.alias ?? ""
        sheet = true
    }
    func dismiss() {
        token = ""
        showToken = false
        copied = false
        discard = false
        issued = false
        selected = nil
        sheet = false
        alert = ""
        name = ""
    }
    func notify(_ message: String) {
        info = message
        let this = UUID()
        notification = this
        Task {
            try? await Task.sleep(nanoseconds:3_500_000_000)
            if this == notification {info = ""}
        }
    }
    func commit() {
        guard open && sheet && !busy && !issued && ready else {return}
        let current = session
        let request = Request(op:action.rawValue, alias:name, user:selected)
        busy = true
        alert = ""
        Task {
            let r = await LocalRegistry.send(request)
            guard current == session else {return}
            busy = false
            if let error = r.error {alert = error; return}
            filter = .all
            query = ""
            if action == .create || action == .rotate {
                guard let secret = r.token, secret.count == 64 else {
                    alert = "No se recibió el token. Actualiza la lista y renuévalo si es necesario."
                    return
                }
                token = secret
                issued = true
                lastUse = Date()
            } else {
                notify(action == .revoke ? "Acceso revocado. Historial conservado." : "Alias actualizado.")
                dismiss()
            }
            refresh()
        }
    }
    func copy() {
        guard open && issued && !token.isEmpty else {return}
        let p = NSPasteboard.general
        p.prepareForNewContents(with:.currentHostOnly)
        let item = NSPasteboardItem()
        item.setString(token, forType:.string)
        item.setData(Data(),forType:.init("org.nspasteboard.ConcealedType"))
        item.setData(Data(),forType:.init("org.nspasteboard.TransientType"))
        guard p.writeObjects([item]) else {alert = "No se ha podido copiar. Inténtalo otra vez.";return}
        clipboardVersion = p.changeCount
        clearAt = Date().addingTimeInterval(60)
        copied = true
        alert = ""
    }
    func clearClipboard() {
        if let n = clipboardVersion, NSPasteboard.general.changeCount == n {
            NSPasteboard.general.prepareForNewContents(with:.currentHostOnly)
        }
        clipboardVersion = nil
        copied = false
        clearAt = .distantFuture
    }
}
