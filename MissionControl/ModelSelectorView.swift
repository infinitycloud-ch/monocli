import SwiftUI

struct ModelSelectorView: View {
    @EnvironmentObject var llmManager: LLMProviderManager

    var body: some View {
        HStack(spacing: 6) {
            Menu {
                ForEach(LLMProviderManager.availableModels) { model in
                    Button(action: { llmManager.selectModel(model) }) {
                        HStack {
                            Image(systemName: model.icon)
                            Text("\(model.name) — \(model.specialty)")
                            Spacer()
                            if let up = llmManager.healthStatus[model.id] {
                                Image(systemName: up ? "checkmark.circle.fill" : "xmark.circle.fill")
                                    .foregroundColor(up ? .green : .red)
                            }
                            if model.id == llmManager.selectedModel.id {
                                Image(systemName: "checkmark")
                            }
                        }
                    }
                }

                Divider()

                Button(action: { Task { await llmManager.checkAllHealth() } }) {
                    Label("Verifier les backends", systemImage: "arrow.clockwise")
                }
            } label: {
                HStack(spacing: 4) {
                    // Health dot
                    Circle()
                        .fill(healthColor)
                        .frame(width: 8, height: 8)

                    Image(systemName: llmManager.selectedModel.icon)
                        .font(.caption)

                    Text(llmManager.selectedModel.name)
                        .font(.caption)
                        .fontWeight(.medium)

                    Image(systemName: "chevron.down")
                        .font(.system(size: 8))
                }
                .foregroundColor(.primary)
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(Color(.controlBackgroundColor))
                .cornerRadius(6)
                .overlay(
                    RoundedRectangle(cornerRadius: 6)
                        .stroke(Color.secondary.opacity(0.3), lineWidth: 1)
                )
            }
            .menuStyle(.borderlessButton)
            .fixedSize()

            if llmManager.isCheckingHealth {
                ProgressView()
                    .scaleEffect(0.6)
                    .frame(width: 12, height: 12)
            }
        }
        .onAppear {
            Task { await llmManager.checkAllHealth() }
        }
    }

    private var healthColor: Color {
        guard let up = llmManager.healthStatus[llmManager.selectedModel.id] else {
            return .gray
        }
        return up ? .green : .red
    }
}
