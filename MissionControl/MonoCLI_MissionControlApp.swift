import SwiftUI

@main
struct MonoCLI_MissionControlApp: App {
    @StateObject private var memoryManager = MemoryManager()
    @StateObject private var profileManager = ProfileManager()
    @StateObject private var llmManager = LLMProviderManager()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(memoryManager)
                .environmentObject(profileManager)
                .environmentObject(llmManager)
                .frame(minWidth: 1200, minHeight: 800)
        }
        .windowStyle(.titleBar)
        .windowToolbarStyle(.unified)

        Settings {
            SettingsView()
                .environmentObject(profileManager)
        }
    }
}