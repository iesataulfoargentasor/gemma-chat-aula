import SwiftUI
import AppKit

let orange = Color(red:0.76,green:0.257,blue:0.043)
let ink = Color(red:0.15,green:0.127,blue:0.115)
let muted = Color(red:0.405,green:0.37,blue:0.34)
let cream = Color(red:0.985,green:0.963,blue:0.935)
let lineColor = Color(red:0.90,green:0.88,blue:0.85)
let green = Color(red:0.08,green:0.42,blue:0.31)

struct Brand: View {
    var size: CGFloat
    var body: some View {
        ZStack {
            ForEach(0..<4) { n in
                Path { p in
                    let a = size/64
                    p.move(to:CGPoint(x:32*a,y:32*a))
                    p.addCurve(to:CGPoint(x:32*a,y:4*a),control1:CGPoint(x:20*a,y:21*a),control2:CGPoint(x:20*a,y:9*a))
                    p.addCurve(to:CGPoint(x:32*a,y:32*a),control1:CGPoint(x:44*a,y:9*a),control2:CGPoint(x:44*a,y:21*a))
                }.stroke(Color(red:0.86,green:0.33,blue:0.03), style:StrokeStyle(lineWidth:size*0.08,lineJoin:.round)).rotationEffect(.degrees(Double(n)*90))
            }
        }.frame(width:size,height:size).accessibilityHidden(true)
    }
}
struct Push: ButtonStyle {
    var filled = true
    var danger = false
    @Environment(\.isEnabled) var enabled
    func makeBody(configuration:Configuration) -> some View {
        configuration.label.font(.system(size:14,weight:.semibold))
            .foregroundStyle(filled ? .white : ink).padding(.horizontal,16).frame(height:38)
            .background(filled ? (danger ? Color(red:0.74,green:0.16,blue:0.12) : orange) : Color.white,in:RoundedRectangle(cornerRadius:10))
            .overlay(RoundedRectangle(cornerRadius:10).stroke(filled ? .clear : lineColor))
            .opacity(enabled ? (configuration.isPressed ? 0.75 : 1) : 0.48)
            .contentShape(Rectangle())
    }
}
struct Screen: View {
    @ObservedObject var p: Panel
    var body: some View {
        Group {
            if p.open {
                HStack(spacing:0) {
                    sidebar
                    Rectangle().fill(lineColor).frame(width:1)
                    content
                }
            } else {locked}
        }
        .background(Color.white).foregroundStyle(ink).tint(orange)
        .frame(minWidth:850,minHeight:548)
        .preferredColorScheme(.light)
        .sheet(isPresented:$p.sheet) {
            Editor(p:p).interactiveDismissDisabled()
        }
    }
    var locked: some View {
        ZStack(alignment:.bottom) {
            LinearGradient(colors:[.white,cream],startPoint:.top,endPoint:.bottom)
            if let url = Bundle.main.url(forResource:"valle",withExtension:"svg"),let img = NSImage(contentsOf:url) {
                Image(nsImage:img).resizable().frame(maxHeight:215).accessibilityHidden(true)
            }
            VStack(spacing:16) {
                Brand(size:58)
                Text("Gemma Aula").font(.system(size:38,weight:.bold,design:.rounded)).tracking(-1.3)
                Text("Usuarios y tokens de Gemma Chat").font(.system(size:16)).foregroundStyle(muted)
                Button(action:p.unlock) {
                    Label(p.busy ? "Verificando…" : "Desbloquear",systemImage:"touchid").frame(minWidth:150)
                }.buttonStyle(Push()).disabled(p.busy).keyboardShortcut(.defaultAction).padding(.top,10)
                Text(p.alert.isEmpty ? "Usa Touch ID o la contraseña de este Mac." : p.alert)
                    .font(.system(size:13)).foregroundStyle(p.alert.isEmpty ? muted : orange)
            }.padding(.bottom,100).frame(maxWidth:.infinity,maxHeight:.infinity)
        }.ignoresSafeArea()
    }
    func heading(_ title:String) -> some View {
        Text(title).font(.system(size:11,weight:.semibold)).tracking(1.2).foregroundStyle(muted).padding(.leading,12).padding(.bottom,4)
    }
    func destination(_ label:String,_ host:String) -> some View {
        HStack(spacing:8) {
            Link(destination:URL(string:host)!) {
                Label(label,systemImage:"arrow.up.right.square").labelStyle(.titleAndIcon)
            }.foregroundStyle(ink).help("Abrir Gemma Chat en \(label)")
            Spacer()
            Button {
                let board = NSPasteboard.general
                board.clearContents()
                if board.setString(host,forType:.string) {p.notify("Enlace de \(label) copiado.")}
            } label:{Image(systemName:"doc.on.doc").frame(width:24,height:26)}
            .buttonStyle(.plain).foregroundStyle(muted).help("Copiar enlace de \(label)").accessibilityLabel("Copiar enlace de \(label)")
        }.font(.system(size:14)).padding(.horizontal,12).frame(height:34)
    }
    var sidebar: some View {
        VStack(alignment:.leading,spacing:4) {
            HStack(spacing:9) {
                Brand(size:34)
                Text("Gemma Aula").font(.system(size:19,weight:.bold,design:.rounded)).tracking(-0.55)
            }.padding(.leading,9).padding(.bottom,36)
            heading("USUARIOS")
            ForEach(Filter.allCases,id:\.self) { filter in
                let current = filter == p.filter
                Button {
                    p.filter = filter
                    p.query = ""
                } label: {
                    HStack(spacing:10) {
                        Image(systemName:filter.symbol).frame(width:20)
                        Text(filter.rawValue)
                        Spacer()
                        Text(p.ready ? String(p.users.filter{filter.accepts($0)}.count) : "–").monospacedDigit().font(.system(size:13,weight:.medium))
                    }.font(.system(size:14,weight:current ? .semibold : .regular))
                        .padding(.horizontal,12).frame(height:39)
                        .foregroundStyle(current ? orange : ink)
                        .background(current ? orange.opacity(0.10) : .clear,in:RoundedRectangle(cornerRadius:9))
                        .contentShape(Rectangle())
                }.buttonStyle(.plain)
            }
            Divider().padding(.vertical,18)
            heading("GEMMA CHAT")
            destination("Chat local","http://127.0.0.1:8788/")
            Spacer()
            Divider().padding(.bottom,14)
            HStack {
                Image(systemName:"person.crop.circle.badge.checkmark").font(.system(size:24)).foregroundStyle(orange)
                VStack(alignment:.leading,spacing:3) {
                    Text("Administrador").font(.system(size:13,weight:.semibold))
                    Text("Solo en este Mac").font(.system(size:12)).foregroundStyle(muted)
                }
                Spacer()
                Button(action:p.lock) {Image(systemName:"lock").font(.system(size:16)).frame(width:30,height:30)}
                    .buttonStyle(.plain).help("Bloquear panel (⌘L)").accessibilityLabel("Bloquear panel").keyboardShortcut("l")
            }.padding(.horizontal,7)
        }.padding(.horizontal,16).padding(.top,38).padding(.bottom,23).frame(width:228).background(cream).ignoresSafeArea()
    }
    var content: some View {
        VStack(alignment:.leading,spacing:20) {
            HStack {
                VStack(alignment:.leading,spacing:6) {
                    Text("Usuarios").font(.system(size:30,weight:.bold)).tracking(-0.7)
                    Text("Gestiona el acceso a los modelos de tu equipo.").foregroundStyle(muted).font(.system(size:14))
                }
                Spacer()
                Button {p.edit(.create)} label:{Label("Nuevo usuario",systemImage:"plus")}
                    .buttonStyle(Push()).keyboardShortcut("n").disabled(!p.ready || p.busy)
            }
            HStack(spacing:10) {
                HStack(spacing:8) {
                    Image(systemName:"magnifyingglass").foregroundStyle(muted)
                    TextField("Buscar por alias",text:$p.query).textFieldStyle(.plain).font(.system(size:14))
                    if !p.query.isEmpty {
                        Button {p.query = ""} label:{Image(systemName:"xmark.circle.fill").foregroundStyle(muted)}.buttonStyle(.plain).accessibilityLabel("Limpiar búsqueda")
                    }
                }.padding(.horizontal,12).frame(height:37).overlay(RoundedRectangle(cornerRadius:9).stroke(lineColor))
                Button(action:p.refresh) {
                    Image(systemName:"arrow.clockwise").frame(width:37,height:37).contentShape(Rectangle())
                }.buttonStyle(.plain).overlay(RoundedRectangle(cornerRadius:9).stroke(lineColor)).disabled(p.busy).help("Actualizar (⌘R)").keyboardShortcut("r")
            }
            if !p.alert.isEmpty && !p.sheet {
                Label(p.alert,systemImage:"exclamationmark.triangle").foregroundStyle(orange).fixedSize(horizontal:false,vertical:true)
            }
            if !p.ready {
                VStack(spacing:14) {
                    if p.busy {ProgressView()} else { Button("Volver a intentar",action:p.refresh).buttonStyle(Push(filled:false)) }
                }.frame(maxWidth:.infinity,maxHeight:.infinity)
            } else if p.filtered.isEmpty {
                empty
            } else {
                VStack(spacing:0) {
                    HStack(spacing:10) {
                        Text("Alias").frame(maxWidth:.infinity,alignment:.leading)
                        Text("Estado").frame(width:94,alignment:.leading)
                        Text("Último cambio").frame(width:140,alignment:.leading)
                        Text("Acciones").frame(width:74,alignment:.center)
                    }.font(.system(size:12,weight:.semibold)).foregroundStyle(muted).padding(.horizontal,15).frame(height:38).background(cream.opacity(0.8))
                    ScrollView {
                        LazyVStack(spacing:0) {
                            ForEach(p.filtered) {guest in
                                GuestRow(p:p,guest:guest)
                                Divider()
                            }
                        }
                    }
                }.clipShape(RoundedRectangle(cornerRadius:12)).overlay(RoundedRectangle(cornerRadius:12).stroke(lineColor))
            }
            HStack {
                if p.info.isEmpty {
                    Label("Tu token personal y tus conversaciones se gestionan por separado.",systemImage:"lock.shield").foregroundStyle(muted)
                } else {
                    Label(p.info,systemImage:"checkmark.circle.fill").foregroundStyle(green)
                }
                Spacer()
                if p.busy && p.ready {ProgressView().controlSize(.small)}
            }.font(.system(size:12))
        }.padding(.horizontal,30).padding(.top,32).padding(.bottom,22).frame(maxWidth:.infinity,maxHeight:.infinity)
    }
    var empty: some View {
        let start = p.users.isEmpty && p.filter == .all && p.query.isEmpty
        return VStack(spacing:14) {
            HStack(spacing:-10) {
                ForEach(0..<3) { n in
                    let c = [green,orange,Color.indigo][n]
                    Image(systemName:n == 1 ? "person.badge.key.fill" : "person.fill")
                        .font(.system(size:n == 1 ? 28 : 19,weight:.medium))
                        .foregroundStyle(c).frame(width:n == 1 ? 68 : 49,height:n == 1 ? 68 : 49)
                        .background(c.opacity(0.13),in:Circle()).background(.white,in:Circle())
                        .overlay(Circle().stroke(.white,lineWidth:4)).zIndex(n == 1 ? 1 : 0)
                }
            }.accessibilityHidden(true)
            Text(start ? "Crea tu primer usuario" : "Sin resultados").font(.system(size:20,weight:.semibold))
            Text(start ? "Crea un token por persona para que cada una tenga su propio historial en las dos webs." : "Prueba con otro alias o cambia el filtro de usuarios.")
                .multilineTextAlignment(.center).lineSpacing(3).foregroundStyle(muted).font(.system(size:14)).frame(maxWidth:355)
            if !start {
                Button("Ver todos") {p.query = "";p.filter = .all}.buttonStyle(Push(filled:false))
            }
        }.frame(maxWidth:.infinity,maxHeight:.infinity).overlay(RoundedRectangle(cornerRadius:14).stroke(lineColor))
    }
}
struct GuestRow: View {
    @ObservedObject var p: Panel
    let guest: Guest
    var body: some View {
        let color = guest.active ? green : muted
        HStack(spacing:10) {
            HStack(spacing:10) {
                Text(String(guest.alias.prefix(1)).uppercased()).font(.system(size:15,weight:.semibold)).foregroundStyle(orange)
                    .frame(width:34,height:34).background(cream,in:Circle())
                Text(guest.alias).font(.system(size:14,weight:.medium)).lineLimit(2).help(guest.alias)
            }.frame(maxWidth:.infinity,alignment:.leading)
            HStack(spacing:5) {
                Circle().fill(color).frame(width:6,height:6)
                Text(guest.active ? "Activo" : "Revocado")
            }.font(.system(size:12,weight:.medium)).foregroundStyle(color).padding(.horizontal,9).padding(.vertical,5)
                .background(color.opacity(0.095),in:Capsule()).frame(width:94,alignment:.leading)
            Text(guest.date).font(.system(size:12)).foregroundStyle(muted).frame(width:140,alignment:.leading)
            Menu {
                Button {p.edit(.rename,guest)} label:{Label("Editar alias",systemImage:"pencil")}
                Button {p.edit(.rotate,guest)} label:{Label(guest.active ? "Renovar token" : "Reactivar acceso",systemImage:"key")}
                if guest.active {
                    Divider()
                    Button(role:.destructive) {p.edit(.revoke,guest)} label:{Label("Revocar acceso",systemImage:"minus.circle")}
                }
            } label:{
                Image(systemName:"ellipsis.circle").font(.system(size:19)).frame(width:42,height:32)
            }.menuStyle(.borderlessButton).menuIndicator(.hidden).fixedSize().frame(width:74)
                .disabled(p.busy).help("Gestionar a \(guest.alias)").accessibilityLabel("Gestionar a \(guest.alias)")
        }.padding(.horizontal,15).frame(height:62)
    }
}
