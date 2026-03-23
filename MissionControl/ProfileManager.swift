import Foundation
import Combine
import SwiftUI

struct Profile: Identifiable, Codable, Equatable {
    let id: UUID
    let name: String
    let path: String
    let description: String
    let createdAt: Date

    init(name: String, path: String, description: String, createdAt: Date) {
        self.id = UUID()
        self.name = name
        self.path = path
        self.description = description
        self.createdAt = createdAt
    }

    var displayName: String {
        name
    }

    var memoryDbPath: String {
        "\(path)/monocli_memory.db"
    }

    var sessionLogsPath: String {
        "\(path)/session_logs"
    }
}

class ProfileManager: ObservableObject {
    @Published var profiles: [Profile] = []
    @Published var selectedProfile: Profile?

    private let profilesConfigPath = "~//moulinsart/projects/mono-cli/profiles.json"

    init() {
        loadProfiles()
        createDefaultProfilesIfNeeded()
    }

    private func loadProfiles() {
        guard FileManager.default.fileExists(atPath: profilesConfigPath) else {
            createDefaultProfiles()
            return
        }

        do {
            let data = try Data(contentsOf: URL(fileURLWithPath: profilesConfigPath))
            profiles = try JSONDecoder().decode([Profile].self, from: data)
        } catch {
            print("Erreur chargement profils: \(error)")
            createDefaultProfiles()
        }
    }

    private func saveProfiles() {
        do {
            let data = try JSONEncoder().encode(profiles)
            try data.write(to: URL(fileURLWithPath: profilesConfigPath))
        } catch {
            print("Erreur sauvegarde profils: \(error)")
        }
    }

    private func createDefaultProfilesIfNeeded() {
        if profiles.isEmpty {
            createDefaultProfiles()
        }
    }

    private func createDefaultProfiles() {
        let baseProjectPath = "~//moulinsart/projects"

        let defaultProfiles = [
            Profile(
                name: "Projet Web",
                path: "\(baseProjectPath)/mono-cli/profiles/web",
                description: "Développement web avec React, Node.js",
                createdAt: Date()
            ),
            Profile(
                name: "Scripting macOS",
                path: "\(baseProjectPath)/mono-cli/profiles/macos",
                description: "Scripts Bash, Swift, automatisation macOS",
                createdAt: Date()
            ),
            Profile(
                name: "Data Science",
                path: "\(baseProjectPath)/mono-cli/profiles/datascience",
                description: "Python, pandas, analyse de données",
                createdAt: Date()
            ),
            Profile(
                name: "iOS Development",
                path: "\(baseProjectPath)/mono-cli/profiles/ios",
                description: "Swift, SwiftUI, Xcode",
                createdAt: Date()
            )
        ]

        for profile in defaultProfiles {
            createProfile(profile)
        }
    }

    func createProfile(_ profile: Profile) {
        // Créer les dossiers nécessaires
        let fileManager = FileManager.default

        do {
            try fileManager.createDirectory(atPath: profile.path, withIntermediateDirectories: true)
            try fileManager.createDirectory(atPath: profile.sessionLogsPath, withIntermediateDirectories: true)

            profiles.append(profile)
            saveProfiles()

            print("✅ Profil créé: \(profile.name) -> \(profile.path)")
        } catch {
            print("❌ Erreur création profil: \(error)")
        }
    }

    func deleteProfile(_ profile: Profile) {
        profiles.removeAll { $0.id == profile.id }

        // Supprimer le dossier (optionnel)
        try? FileManager.default.removeItem(atPath: profile.path)

        saveProfiles()
    }

    func addCustomProfile(name: String, path: String, description: String) {
        let profile = Profile(
            name: name,
            path: path,
            description: description,
            createdAt: Date()
        )

        createProfile(profile)
    }
}

// MARK: - Profile Selector View
struct ProfileSelectorView: View {
    @EnvironmentObject var profileManager: ProfileManager
    @Binding var selectedProfile: Profile?

    var body: some View {
        Menu {
            ForEach(profileManager.profiles) { profile in
                Button(action: {
                    selectedProfile = profile
                }) {
                    HStack {
                        Text(profile.name)
                        if selectedProfile?.id == profile.id {
                            Spacer()
                            Image(systemName: "checkmark")
                        }
                    }
                }
            }

            Divider()

            Button("Gérer les profils...") {
                // TODO: Ouvrir fenêtre de gestion des profils
            }
        } label: {
            HStack {
                Image(systemName: "person.2.fill")
                Text(selectedProfile?.name ?? "Sélectionner un profil")
                Image(systemName: "chevron.down")
                    .font(.caption)
            }
        }
        .menuStyle(.borderlessButton)
    }
}

// MARK: - Profile Settings View
struct ProfileSettingsView: View {
    @EnvironmentObject var profileManager: ProfileManager
    @State private var newProfileName = ""
    @State private var newProfilePath = ""
    @State private var newProfileDescription = ""
    @State private var showingAddProfile = false

    var body: some View {
        Form {
            Section("Profils MonoCLI") {
                List {
                    ForEach(profileManager.profiles) { profile in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(profile.name)
                                .font(.headline)

                            Text(profile.description)
                                .font(.caption)
                                .foregroundColor(.secondary)

                            Text(profile.path)
                                .font(.caption2)
                                .foregroundColor(.secondary)
                        }
                        .padding(.vertical, 4)
                    }
                    .onDelete(perform: deleteProfiles)
                }

                Button("Ajouter un profil") {
                    showingAddProfile = true
                }
            }
        }
        .frame(width: 500, height: 400)
        .sheet(isPresented: $showingAddProfile) {
            AddProfileView(
                name: $newProfileName,
                path: $newProfilePath,
                description: $newProfileDescription,
                isPresented: $showingAddProfile,
                onAdd: {
                    profileManager.addCustomProfile(
                        name: newProfileName,
                        path: newProfilePath,
                        description: newProfileDescription
                    )
                    clearNewProfileFields()
                }
            )
        }
    }

    private func deleteProfiles(offsets: IndexSet) {
        for index in offsets {
            profileManager.deleteProfile(profileManager.profiles[index])
        }
    }

    private func clearNewProfileFields() {
        newProfileName = ""
        newProfilePath = ""
        newProfileDescription = ""
    }
}

struct AddProfileView: View {
    @Binding var name: String
    @Binding var path: String
    @Binding var description: String
    @Binding var isPresented: Bool
    let onAdd: () -> Void

    var body: some View {
        VStack(spacing: 16) {
            Text("Nouveau Profil")
                .font(.headline)

            Form {
                TextField("Nom du profil", text: $name)
                TextField("Chemin (dossier)", text: $path)
                TextField("Description", text: $description)
            }

            HStack {
                Button("Annuler") {
                    isPresented = false
                }

                Spacer()

                Button("Créer") {
                    onAdd()
                    isPresented = false
                }
                .disabled(name.isEmpty || path.isEmpty)
            }
        }
        .padding()
        .frame(width: 400, height: 250)
    }
}