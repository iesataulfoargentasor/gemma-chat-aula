import Combine
import SwiftUI
import AppKit

@main
struct Gemma: App {
    @StateObject private var p = Panel()
    let clock = Timer.publish(every:1,on:.main,in:.common).autoconnect()
    let workspace = NSWorkspace.shared.notificationCenter
    var body: some Scene {
        Window("Gemma Admin",id:"principal") {
            Screen(p:p)
                .onAppear {
                    p.events = NSEvent.addLocalMonitorForEvents(matching:[.leftMouseDown,.rightMouseDown,.keyDown,.scrollWheel]) { event in
                        p.activity()
                        return event
                    }
                }
                .onDisappear {
                    p.lock()
                    if let monitor = p.events {NSEvent.removeMonitor(monitor);p.events = nil}
                }
                .onReceive(clock) {_ in p.tick()}
                .onReceive(workspace.publisher(for:NSWorkspace.willSleepNotification)) {_ in p.lock()}
                .onReceive(workspace.publisher(for:NSWorkspace.screensDidSleepNotification)) {_ in p.lock()}
                .onReceive(workspace.publisher(for:NSWorkspace.sessionDidResignActiveNotification)) {_ in p.lock()}
                .onReceive(NotificationCenter.default.publisher(for:NSApplication.willTerminateNotification)) {_ in p.lock()}
                .onReceive(NotificationCenter.default.publisher(for:NSApplication.didResignActiveNotification)) {_ in p.showToken = false}
        }.defaultSize(width:965,height:620)
            .windowStyle(.hiddenTitleBar).windowResizability(.contentMinSize)
            .commands {CommandGroup(replacing:.newItem) {}}
    }
}
