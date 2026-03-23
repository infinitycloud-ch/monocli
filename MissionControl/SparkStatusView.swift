import SwiftUI

struct SparkService: Identifiable {
    let id = UUID()
    let name: String
    let port: Int
    let path: String
    var isOnline: Bool = false
    var detail: String = ""
}

struct SparkStatusView: View {
    @AppStorage("sparkIP") private var sparkIP = "<SPARK_IP>"
    @AppStorage("sparkOllamaPort") private var sparkOllamaPort = 11434

    @State private var services: [SparkService] = []
    @State private var isRefreshing = false
    @State private var lastRefresh: Date? = nil

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            // Header
            HStack {
                Image(systemName: "server.rack")
                    .font(.title2)
                    .foregroundColor(.purple)
                Text("Spark GPU Status")
                    .font(.title2)
                    .fontWeight(.bold)

                Spacer()

                if let date = lastRefresh {
                    Text(date, style: .time)
                        .font(.caption)
                        .foregroundColor(.secondary)
                }

                Button(action: { Task { await refreshAll() } }) {
                    HStack(spacing: 4) {
                        if isRefreshing {
                            ProgressView()
                                .controlSize(.small)
                        } else {
                            Image(systemName: "arrow.clockwise")
                        }
                        Text("Refresh")
                    }
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    .background(Color.purple.opacity(0.15))
                    .cornerRadius(8)
                }
                .buttonStyle(.plain)
                .disabled(isRefreshing)
            }
            .padding(.bottom, 4)

            // Services list
            GroupBox {
                VStack(alignment: .leading, spacing: 10) {
                    ForEach(services) { service in
                        HStack(spacing: 12) {
                            Circle()
                                .fill(service.isOnline ? Color.green : Color.red.opacity(0.6))
                                .frame(width: 10, height: 10)

                            Text(service.name)
                                .fontWeight(.medium)
                                .frame(width: 100, alignment: .leading)

                            Text(":\(service.port)")
                                .font(.system(.body, design: .monospaced))
                                .foregroundColor(.secondary)
                                .frame(width: 60, alignment: .leading)

                            Text(service.isOnline ? "OK" : "OFF")
                                .font(.system(.caption, design: .monospaced))
                                .fontWeight(.semibold)
                                .foregroundColor(service.isOnline ? .green : .red)
                                .frame(width: 30)

                            if !service.detail.isEmpty {
                                Text(service.detail)
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                                    .lineLimit(1)
                            }

                            Spacer()
                        }
                        .padding(.vertical, 2)

                        if service.id != services.last?.id {
                            Divider()
                        }
                    }
                }
                .padding(4)
            }

            // Connection info
            HStack {
                Image(systemName: "network")
                    .foregroundColor(.secondary)
                Text("IP: \(sparkIP)")
                    .font(.system(.body, design: .monospaced))
                    .foregroundColor(.secondary)

                Spacer()

                let onlineCount = services.filter { $0.isOnline }.count
                Text("\(onlineCount)/\(services.count) services online")
                    .font(.caption)
                    .foregroundColor(.secondary)
            }

            Spacer()
        }
        .padding()
        .onAppear {
            initServices()
            Task { await refreshAll() }
        }
    }

    private func initServices() {
        services = [
            SparkService(name: "Ollama", port: sparkOllamaPort, path: "/api/tags"),
            SparkService(name: "Nemotron", port: 8000, path: "/health"),
            SparkService(name: "TTS", port: 8001, path: "/health"),
            SparkService(name: "Whisper", port: 8085, path: "/health"),
            SparkService(name: "Bot FR", port: 7861, path: "/"),
            SparkService(name: "ComfyUI", port: 8188, path: "/"),
        ]
    }

    private func refreshAll() async {
        isRefreshing = true
        defer {
            isRefreshing = false
            lastRefresh = Date()
        }

        await withTaskGroup(of: (Int, Bool, String).self) { group in
            for (index, service) in services.enumerated() {
                group.addTask {
                    let (online, detail) = await pingService(port: service.port, path: service.path, name: service.name)
                    return (index, online, detail)
                }
            }

            for await (index, online, detail) in group {
                if index < services.count {
                    services[index].isOnline = online
                    services[index].detail = detail
                }
            }
        }
    }

    private func pingService(port: Int, path: String, name: String) async -> (Bool, String) {
        let urlString = "http://\(sparkIP):\(port)\(path)"
        guard let url = URL(string: urlString) else {
            return (false, "Invalid URL")
        }

        var request = URLRequest(url: url)
        request.timeoutInterval = 3

        do {
            let (data, response) = try await URLSession.shared.data(for: request)
            guard let httpResponse = response as? HTTPURLResponse else {
                return (false, "No HTTP response")
            }

            if httpResponse.statusCode >= 200 && httpResponse.statusCode < 400 {
                // Extract detail for Ollama (model list)
                if name == "Ollama", let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                   let models = json["models"] as? [[String: Any]] {
                    let names = models.compactMap { $0["name"] as? String }
                    let summary = names.prefix(3).joined(separator: ", ")
                    return (true, names.count > 3 ? "\(summary)... (\(names.count))" : summary)
                }
                return (true, "")
            } else {
                return (false, "HTTP \(httpResponse.statusCode)")
            }
        } catch {
            return (false, "")
        }
    }
}
