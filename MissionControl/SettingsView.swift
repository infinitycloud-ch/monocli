import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var profileManager: ProfileManager
    @AppStorage("sparkIP") private var sparkIP = "<SPARK_IP>"
    @AppStorage("sparkOllamaPort") private var sparkOllamaPort = 11434

    var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            Text("Parametres de l'Observatoire")
                .font(.title2)
                .fontWeight(.bold)

            GroupBox(label: Label("Base de Donnees", systemImage: "externaldrive.fill")) {
                VStack(alignment: .leading, spacing: 8) {
                    HStack {
                        Text("Fichier:")
                            .fontWeight(.medium)
                        Text("monocli.db")
                            .font(.system(.body, design: .monospaced))
                            .foregroundColor(.secondary)
                    }

                    HStack {
                        Text("Chemin:")
                            .fontWeight(.medium)
                        Text("~//moulinsart/projects/mono-cli/")
                            .font(.system(.caption, design: .monospaced))
                            .foregroundColor(.secondary)
                    }
                }
            }

            GroupBox(label: Label("Spark GPU", systemImage: "server.rack")) {
                VStack(alignment: .leading, spacing: 8) {
                    HStack {
                        Text("IP:")
                            .fontWeight(.medium)
                            .frame(width: 80, alignment: .leading)
                        TextField("<SPARK_IP>", text: $sparkIP)
                            .textFieldStyle(.roundedBorder)
                            .font(.system(.body, design: .monospaced))
                    }
                    HStack {
                        Text("Port Ollama:")
                            .fontWeight(.medium)
                            .frame(width: 80, alignment: .leading)
                        TextField("11434", value: $sparkOllamaPort, format: .number)
                            .textFieldStyle(.roundedBorder)
                            .font(.system(.body, design: .monospaced))
                    }
                }
            }

            GroupBox(label: Label("Mode d'Observation", systemImage: "eye.fill")) {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Lecture seule des donnees SQLite")
                    Text("Rafraichissement manuel via boutons")
                    Text("Connexion reseau pour Spark GPU")
                }
                .font(.caption)
                .foregroundColor(.secondary)
            }

            Spacer()

            Text("Version 2.1 - Observatoire + Spark GPU")
                .font(.footnote)
                .foregroundColor(.secondary)
        }
        .padding()
        .frame(width: 400, height: 400)
    }
}