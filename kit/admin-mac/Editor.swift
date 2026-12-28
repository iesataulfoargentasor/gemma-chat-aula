import SwiftUI

struct Editor: View {
    @ObservedObject var p: Panel
    @FocusState private var editing: Bool
    var entering: Bool {p.action == .rename || p.action == .create}
    var title: String {
        if p.issued {return "Token de " + p.name}
        switch p.action {
        case .create:return "Nuevo usuario"
        case .rename:return "Editar alias"
        case .rotate:return p.selected?.active == true ? "Renovar token" : "Reactivar acceso"
        case .revoke:return "Revocar acceso"
        case .list:return ""
        }
    }
    var explanation: String {
        if p.issued {return "Entrega este token solo a su titular por un canal privado. Al cerrar esta ventana ya no podrás consultarlo."}
        switch p.action {
        case .create:return "Tendrá acceso a los dos modelos y un historial propio en ambas webs de Gemma Chat."
        case .rename:return "Solo cambia el nombre que ves en este Mac. El token y las conversaciones seguirán siendo los mismos."
        case .rotate:
            let message = p.selected?.active == true ? "El token anterior dejará de funcionar." : "Se generará un token nuevo."
            return "\(message) Dará acceso a todo el historial de esta cuenta. Entrégalo únicamente a la misma persona."
        case .revoke:return "El token dejará de funcionar en las dos webs y en la API. Sus conversaciones se conservarán si decides reactivar el acceso."
        case .list:return ""
        }
    }
    var body: some View {
        VStack(alignment:.leading,spacing:18) {
            HStack(spacing:11) {
                Image(systemName:p.issued ? "key.fill" : (p.action == .revoke ? "minus.circle" : "person.crop.circle"))
                    .font(.system(size:20)).foregroundStyle(orange).frame(width:40,height:40).background(cream,in:Circle())
                Text(title).font(.system(size:21,weight:.bold)).fixedSize(horizontal:false,vertical:true)
            }
            if !p.issued, let u = p.selected {
                Text(u.alias).font(.system(size:16,weight:.semibold)).fixedSize(horizontal:false,vertical:true)
            }
            Text(explanation).foregroundStyle(muted).lineSpacing(3).fixedSize(horizontal:false,vertical:true)
            if p.issued {
                HStack {
                    Text(p.showToken ? p.token : "•••• •••• •••• ••••")
                        .font(.system(size:14,design:.monospaced)).fixedSize(horizontal:false,vertical:true)
                        .frame(maxWidth:.infinity,alignment:.leading).privacySensitive()
                    Button {p.showToken.toggle()} label:{
                        Image(systemName:p.showToken ? "eye.slash" : "eye").frame(width:26,height:28)
                    }.buttonStyle(.plain).accessibilityLabel(p.showToken ? "Ocultar token" : "Mostrar token")
                }.padding(12).background(cream,in:RoundedRectangle(cornerRadius:10))
                Text(p.copied ? "Token copiado. Pégalo en el próximo minuto, antes de bloquear o salir del panel." : "La copia se retira del portapapeles de este Mac al cabo de un minuto.")
                    .foregroundStyle(p.copied ? green : muted).font(.system(size:13)).fixedSize(horizontal:false,vertical:true)
            } else if entering {
                VStack(alignment:.leading,spacing:7) {
                    Text("Alias").fontWeight(.semibold)
                    TextField("Nombre o alias",text:$p.name).textFieldStyle(.plain).focused($editing)
                        .padding(11).background(.white,in:RoundedRectangle(cornerRadius:9))
                        .overlay(RoundedRectangle(cornerRadius:9).stroke(editing ? orange : lineColor))
                        .disabled(p.busy)
                    Text("Hasta 48 caracteres. No introduzcas un token.").font(.caption).foregroundStyle(muted)
                }
            }
            if !p.alert.isEmpty {
                Text(p.alert).foregroundStyle(orange).fixedSize(horizontal:false,vertical:true)
            }
            HStack {
                if p.busy {ProgressView().controlSize(.small)}
                Spacer()
                if p.issued {
                    Button("Cerrar") {if p.copied {p.dismiss()} else {p.discard = true}}
                        .buttonStyle(Push(filled:false)).keyboardShortcut(.cancelAction)
                    Button(action:p.copy) {Label(p.copied ? "Volver a copiar" : "Copiar token",systemImage:p.copied ? "checkmark":"doc.on.doc")}
                        .buttonStyle(Push()).keyboardShortcut(.defaultAction)
                } else {
                    Button("Cancelar",action:p.dismiss).buttonStyle(Push(filled:false)).keyboardShortcut(.cancelAction).disabled(p.busy)
                    Button(p.action == .create ? "Crear y generar token" : (p.action == .rename ? "Guardar" : title),action:p.commit)
                        .buttonStyle(Push(danger:p.action == .revoke))
                        .disabled(p.busy || p.name.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty || (p.action == .rename && p.name == p.selected?.alias))
                }
            }
        }.font(.system(size:14)).padding(28).frame(width:460).background(.white).foregroundStyle(ink)
            .onAppear {editing = entering}
            .alert("¿Cerrar sin copiar el token?",isPresented:$p.discard) {
                Button("Volver",role:.cancel){}
                Button("Cerrar",role:.destructive,action:p.dismiss)
            } message: {Text("Si no lo has guardado, tendrás que renovarlo para obtener otro.")}
    }
}
