import SwiftUI

struct ContentView: View {
    @EnvironmentObject var memoryManager: MemoryManager
    @EnvironmentObject var profileManager: ProfileManager
    @EnvironmentObject var llmManager: LLMProviderManager

    @State private var selectedProfile: Profile? = nil
    @State private var selectedTab = 0

    var body: some View {
        VStack(spacing: 0) {
            // 🎯 Barre d'onglets personnalisée
            HStack {
                Button(action: { selectedTab = 0 }) {
                    Label("Mission Control", systemImage: "brain.head.profile")
                        .foregroundColor(selectedTab == 0 ? .blue : .secondary)
                        .fontWeight(selectedTab == 0 ? .semibold : .regular)
                }
                .buttonStyle(.plain)
                .padding(.horizontal)

                Button(action: { selectedTab = 1 }) {
                    Label("Padawan Scrib", systemImage: "doc.text.magnifyingglass")
                        .foregroundColor(selectedTab == 1 ? .blue : .secondary)
                        .fontWeight(selectedTab == 1 ? .semibold : .regular)
                }
                .buttonStyle(.plain)
                .padding(.horizontal)

                Button(action: { selectedTab = 2 }) {
                    Label("Instructions Jedi", systemImage: "command.square")
                        .foregroundColor(selectedTab == 2 ? .blue : .secondary)
                        .fontWeight(selectedTab == 2 ? .semibold : .regular)
                }
                .buttonStyle(.plain)
                .padding(.horizontal)

                Button(action: { selectedTab = 3 }) {
                    Label("Épreuves", systemImage: "gamecontroller")
                        .foregroundColor(selectedTab == 3 ? .blue : .secondary)
                        .fontWeight(selectedTab == 3 ? .semibold : .regular)
                }
                .buttonStyle(.plain)
                .padding(.horizontal)

                Button(action: { selectedTab = 4 }) {
                    Label("Doctrine", systemImage: "scroll")
                        .foregroundColor(selectedTab == 4 ? .blue : .secondary)
                        .fontWeight(selectedTab == 4 ? .semibold : .regular)
                }
                .buttonStyle(.plain)
                .padding(.horizontal)

                Button(action: { selectedTab = 5 }) {
                    Label("Spark GPU", systemImage: "server.rack")
                        .foregroundColor(selectedTab == 5 ? .purple : .secondary)
                        .fontWeight(selectedTab == 5 ? .semibold : .regular)
                }
                .buttonStyle(.plain)
                .padding(.horizontal)

                Spacer()

                // Selecteur de modele LLM
                ModelSelectorView()

                // Bouton de lancement terminal
                Button(action: launchTerminal) {
                    HStack {
                        Image(systemName: "terminal.fill")
                        Text("Terminal")
                    }
                    .foregroundColor(.white)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    .background(Color.green)
                    .cornerRadius(8)
                }
                .buttonStyle(.plain)
                .padding()
            }
            .background(Color(.controlBackgroundColor))

            Divider()

            // 📋 Contenu selon l'onglet sélectionné
            Group {
                switch selectedTab {
                case 0:
                    // 📡 Mission Control
                    HSplitView {
                        MemorySemanticView()
                            .environmentObject(memoryManager)
                            .frame(minWidth: 400)

                        MemoryEpisodicView()
                            .frame(minWidth: 400)
                    }
                case 1:
                    // 📝 Padawan Scrib
                    PadawanScribView()
                case 2:
                    // 🎯 Instructions Jedi
                    JediInstructionsView()
                case 3:
                    // 🎮 Épreuves Jedi
                    EpreuvesJediView()
                case 4:
                    // 📜 Doctrine du Maître Jedi
                    DoctrineView()
                case 5:
                    SparkStatusView()
                default:
                    EmptyView()
                }
            }
        }
        .onAppear {
            selectedProfile = profileManager.profiles.first
            memoryManager.loadMemory(for: selectedProfile)
        }
        .onChange(of: selectedProfile) { profile in
            memoryManager.loadMemory(for: profile)
        }
    }

    // MARK: - Actions
    private func launchTerminal() {
        print("🚀 DEBUG: Bouton Terminal cliqué !")

        let commandPath = "~//Desktop/🎯monocli-session-terminal.command"
        print("🚀 DEBUG: Lancement du fichier command: \(commandPath)")

        let process = Process()
        process.launchPath = "/usr/bin/open"
        process.arguments = [commandPath]

        do {
            try process.run()
            print("✅ DEBUG: Fichier command lancé avec succès")
        } catch {
            print("❌ DEBUG: Erreur lors du lancement: \(error)")
        }
    }
}