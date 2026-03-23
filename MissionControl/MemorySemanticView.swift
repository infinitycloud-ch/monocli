import SwiftUI

struct MemorySemanticView: View {
    @EnvironmentObject var memoryManager: MemoryManager

    var body: some View {
        VStack(spacing: 0) {
            // Header
            HStack {
                Label("Le Garage", systemImage: "externaldrive.connected.to.line.below")
                    .font(.headline)
                    .foregroundColor(.primary)

                Spacer()

                if memoryManager.isLoading {
                    ProgressView()
                        .scaleEffect(0.8)
                }

                Button(action: memoryManager.refreshData) {
                    Image(systemName: "arrow.clockwise")
                }
                .help("Actualiser les données")
            }
            .padding()
            .background(Color(.controlBackgroundColor))

            Divider()

            // Contenu scrollable avec sections
            ScrollView {
                LazyVStack(spacing: 16) {
                    // 📈 Section Stratégies
                    MemorySectionView(
                        title: "Stratégies",
                        icon: "brain.head.profile",
                        color: .blue,
                        isEmpty: memoryManager.strategies.isEmpty
                    ) {
                        ForEach(memoryManager.strategies.prefix(10)) { strategy in
                            StrategyRowView(strategy: strategy)
                        }
                    }

                    // ⚡ Section Étapes Récentes
                    MemorySectionView(
                        title: "Étapes Récentes",
                        icon: "list.bullet",
                        color: .green,
                        isEmpty: memoryManager.recentSteps.isEmpty
                    ) {
                        ForEach(memoryManager.recentSteps.prefix(15)) { step in
                            StepRowView(step: step)
                        }
                    }

                    // 🏷️ Section Entités
                    MemorySectionView(
                        title: "Entités Fréquentes",
                        icon: "tag.fill",
                        color: .orange,
                        isEmpty: memoryManager.topEntities.isEmpty
                    ) {
                        ForEach(memoryManager.topEntities.prefix(10)) { entity in
                            EntityRowView(entity: entity)
                        }
                    }

                    // 🎯 Section Bonnes Pratiques
                    MemorySectionView(
                        title: "Bonnes Pratiques",
                        icon: "star.fill",
                        color: .purple,
                        isEmpty: memoryManager.bestPractices.isEmpty
                    ) {
                        ForEach(memoryManager.bestPractices.prefix(10)) { practice in
                            BestPracticeRowView(practice: practice)
                        }
                    }
                }
                .padding()
            }
        }
    }
}

struct MemorySectionView<Content: View>: View {
    let title: String
    let icon: String
    let color: Color
    let isEmpty: Bool
    @ViewBuilder let content: Content

    @State private var isExpanded = true

    var body: some View {
        VStack(spacing: 0) {
            // Header section
            HStack {
                Label(title, systemImage: icon)
                    .font(.headline)
                    .foregroundColor(color)

                Spacer()

                Button(action: { isExpanded.toggle() }) {
                    Image(systemName: isExpanded ? "chevron.down" : "chevron.right")
                        .foregroundColor(.secondary)
                }
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(color.opacity(0.1))
            .cornerRadius(8)
            .onTapGesture {
                withAnimation(.easeInOut(duration: 0.2)) {
                    isExpanded.toggle()
                }
            }

            // Content
            if isExpanded {
                VStack(spacing: 4) {
                    if isEmpty {
                        Text("Aucune donnée disponible")
                            .font(.caption)
                            .foregroundColor(.secondary)
                            .padding(.vertical, 8)
                    } else {
                        content
                    }
                }
                .padding(.top, 8)
                .transition(.asymmetric(
                    insertion: .opacity.combined(with: .scale(scale: 0.95)),
                    removal: .opacity
                ))
            }
        }
        .background(Color(.controlBackgroundColor).opacity(0.3))
        .cornerRadius(12)
    }
}

struct StrategyRowView: View {
    let strategy: Strategy

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text(strategy.name)
                    .font(.system(.body, design: .monospaced))
                    .fontWeight(.medium)

                Text(strategy.objective)
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .lineLimit(2)
            }

            Spacer()

            VStack(alignment: .trailing, spacing: 2) {
                StatusBadge(status: strategy.status)

                Text(RelativeDateTimeFormatter().localizedString(for: strategy.updatedAt, relativeTo: Date()))
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 6)
        .background(Color(.controlBackgroundColor))
        .cornerRadius(6)
    }
}

struct StepRowView: View {
    let step: Step

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text(step.name)
                    .font(.caption)
                    .fontWeight(.medium)

                Text(step.command)
                    .font(.system(.caption2, design: .monospaced))
                    .foregroundColor(.secondary)
                    .lineLimit(1)
            }

            Spacer()

            VStack(alignment: .trailing, spacing: 2) {
                StatusBadge(status: step.status)

                if let time = step.executionTime {
                    Text("\(time, specifier: "%.2f")s")
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }
            }
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 4)
        .background(Color(.controlBackgroundColor))
        .cornerRadius(4)
    }
}

struct EntityRowView: View {
    let entity: Entity

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                HStack {
                    Text(entity.name)
                        .font(.caption)
                        .fontWeight(.medium)

                    TypeBadge(type: entity.type)
                }

                Text(entity.description)
                    .font(.caption2)
                    .foregroundColor(.secondary)
                    .lineLimit(1)
            }

            Spacer()

            VStack(alignment: .trailing) {
                Text("\(entity.frequency)")
                    .font(.caption)
                    .fontWeight(.bold)
                    .foregroundColor(.orange)
            }
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 4)
        .background(Color(.controlBackgroundColor))
        .cornerRadius(4)
    }
}

struct BestPracticeRowView: View {
    let practice: BestPractice

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text(practice.title)
                    .font(.caption)
                    .fontWeight(.medium)

                Text(practice.category)
                    .font(.caption2)
                    .foregroundColor(.purple)
            }

            Spacer()

            VStack(alignment: .trailing, spacing: 2) {
                Text("\(practice.successRate, specifier: "%.0f")%")
                    .font(.caption)
                    .fontWeight(.bold)
                    .foregroundColor(.green)

                Text(RelativeDateTimeFormatter().localizedString(for: practice.lastUsed, relativeTo: Date()))
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 4)
        .background(Color(.controlBackgroundColor))
        .cornerRadius(4)
    }
}

struct StatusBadge: View {
    let status: String

    var body: some View {
        Text(status.uppercased())
            .font(.caption2)
            .fontWeight(.bold)
            .padding(.horizontal, 6)
            .padding(.vertical, 2)
            .background(statusColor.opacity(0.2))
            .foregroundColor(statusColor)
            .cornerRadius(4)
    }

    private var statusColor: Color {
        switch status.lowercased() {
        case "success", "completed":
            return .green
        case "failed", "error":
            return .red
        case "running", "in_progress":
            return .blue
        default:
            return .secondary
        }
    }
}

struct TypeBadge: View {
    let type: String

    var body: some View {
        Text(type.capitalized)
            .font(.caption2)
            .padding(.horizontal, 4)
            .padding(.vertical, 1)
            .background(Color.orange.opacity(0.2))
            .foregroundColor(.orange)
            .cornerRadius(3)
    }
}