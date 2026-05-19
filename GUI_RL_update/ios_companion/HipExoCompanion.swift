//
//  HipExoCompanion.swift
//
//  A single-file SwiftUI design preview for the proposed iOS companion app
//  to the Hip-Exo controller. Drop into Swift Playgrounds 4 (iPad or Mac)
//  or paste into a single-file Xcode SwiftUI project, hit Run, and click
//  through the screens.
//
//  Uses a synthetic data source so the UI animates without any hardware
//  or BLE setup. To wire to the real device:
//
//    1. Replace SyntheticSampler with a CoreBluetooth-backed class that
//       parses the same 128-byte frame as _runtime/protocol.py.
//    2. Bind its @Published latestSample to ExoModel.
//    3. Add Recorder.swift to persist samples to the Files container.
//
//  Target: iOS 16+, macOS 13+ (SwiftUI 4 features).
//

import SwiftUI
import Combine

// MARK: - Palette (matches v2_coach for visual continuity)

struct Palette {
    let bg:      Color
    let card:    Color
    let line:    Color
    let text:    Color
    let text2:   Color
    let text3:   Color
    let accent:  Color
    let go:      Color
    let warn:    Color
    let stop:    Color
    let L:       Color
    let R:       Color

    static let light = Palette(
        bg:      Color(hex: 0xF5F5F7),
        card:    Color.white,
        line:    Color(hex: 0xE5E5EA),
        text:    Color(hex: 0x1D1D1F),
        text2:   Color(hex: 0x3A3A3C),
        text3:   Color(hex: 0x8E8E93),
        accent:  Color(hex: 0xFF8E53),
        go:      Color(hex: 0x34C759),
        warn:    Color(hex: 0xFF9500),
        stop:    Color(hex: 0xFF3B30),
        L:       Color(hex: 0x0A84FF),
        R:       Color(hex: 0xFF375F)
    )
    static let dark = Palette(
        bg:      Color(hex: 0x0B0B0F),
        card:    Color(hex: 0x1C1C22),
        line:    Color(hex: 0x2F2F38),
        text:    Color(hex: 0xF5F5F7),
        text2:   Color(hex: 0xC7C7CC),
        text3:   Color(hex: 0x8E8E93),
        accent:  Color(hex: 0xFFA15C),
        go:      Color(hex: 0x30D158),
        warn:    Color(hex: 0xFFD60A),
        stop:    Color(hex: 0xFF453A),
        L:       Color(hex: 0x5AC8FA),
        R:       Color(hex: 0xFF9F0A)
    )
}

extension Color {
    init(hex: UInt32) {
        self.init(
            .sRGB,
            red:   Double((hex >> 16) & 0xFF) / 255,
            green: Double((hex >> 8)  & 0xFF) / 255,
            blue:  Double(hex         & 0xFF) / 255,
            opacity: 1.0
        )
    }
}

// MARK: - Model

enum Algo: String, CaseIterable, Identifiable {
    case EG, Samsung, RL, SOGI
    case imuFree = "IMU-Free"
    case Test
    var id: String { rawValue }
}

struct Sample {
    var t: Double
    var angleL: Double
    var angleR: Double
    var torqueL: Double
    var torqueR: Double
}

final class ExoModel: ObservableObject {
    @Published var isConnected = false
    @Published var isRunning = false
    @Published var algo: Algo = .RL
    @Published var maxTorque: Double = 15.0
    @Published var sample = Sample(t: 0, angleL: 0, angleR: 0, torqueL: 0, torqueR: 0)
    @Published var ringBuffer: [Sample] = Array(repeating: Sample(t: 0, angleL: 0, angleR: 0, torqueL: 0, torqueR: 0), count: 200)
    @Published var sessionStart: Date? = nil
    @Published var cycleCount = 0
    @Published var peakTorque: Double = 0.0
    private var sampler = SyntheticSampler()
    private var cancel: AnyCancellable?
    private var lastZcSign = 0

    func startSampling() {
        cancel = sampler.publisher.sink { [weak self] s in
            guard let self = self else { return }
            self.sample = s
            self.ringBuffer.removeFirst()
            self.ringBuffer.append(s)
            let signum = s.angleL >= 0 ? 1 : -1
            if self.lastZcSign != 0 && self.lastZcSign != signum && signum > 0 {
                self.cycleCount += 1
            }
            self.lastZcSign = signum
            self.peakTorque = max(self.peakTorque, abs(s.torqueL), abs(s.torqueR))
        }
        sampler.start()
    }

    func toggleRun() {
        isRunning.toggle()
        if isRunning {
            sessionStart = Date()
            cycleCount = 0; peakTorque = 0; lastZcSign = 0
        }
    }
}

// MARK: - Synthetic sampler (replace with BLE-backed source for production)

final class SyntheticSampler {
    let publisher = PassthroughSubject<Sample, Never>()
    private var timer: Timer?
    private var t: Double = 0
    func start() {
        timer = Timer.scheduledTimer(withTimeInterval: 0.02, repeats: true) { [weak self] _ in
            guard let self = self else { return }
            self.t += 0.02
            let phi = 2 * .pi * 1.0 * self.t
            let aL = 25 * sin(phi) + 5 * sin(2*phi)
            let aR = 25 * sin(phi + .pi) + 5 * sin(2*phi + .pi)
            let tL = -0.35 * aL + 2 * sin(phi - 0.4)
            let tR = -0.35 * aR + 2 * sin(phi + .pi - 0.4)
            self.publisher.send(.init(t: self.t, angleL: aL, angleR: aR, torqueL: tL, torqueR: tR))
        }
    }
    func stop() { timer?.invalidate(); timer = nil }
}

// MARK: - Root

@main struct HipExoApp: App {
    @StateObject var model = ExoModel()
    var body: some Scene {
        WindowGroup { RootView().environmentObject(model)
            .onAppear { model.startSampling() }
        }
    }
}

struct RootView: View {
    @EnvironmentObject var model: ExoModel
    @State private var page: Int = 1   // 0 connect, 1 run, 2 review
    var pal: Palette { .light }
    var body: some View {
        ZStack {
            pal.bg.ignoresSafeArea()
            VStack(spacing: 0) {
                Group {
                    switch page {
                    case 0: ConnectView(pal: pal)
                    case 1: RunView(pal: pal)
                    default: ReviewView(pal: pal)
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                TabBar(page: $page, pal: pal)
            }
        }
    }
}

// MARK: - Tab bar

struct TabBar: View {
    @Binding var page: Int
    let pal: Palette
    var body: some View {
        HStack(spacing: 0) {
            tab("plus.app", "Connect", 0)
            tab("dot.circle.fill", "Run", 1)
            tab("chart.bar.fill", "Review", 2)
        }
        .frame(height: 70)
        .background(pal.card)
        .overlay(Rectangle().frame(height: 1).foregroundColor(pal.line), alignment: .top)
    }
    @ViewBuilder func tab(_ sf: String, _ label: String, _ idx: Int) -> some View {
        Button { page = idx } label: {
            VStack(spacing: 2) {
                Image(systemName: sf)
                    .font(.system(size: 20, weight: .regular))
                Text(label).font(.system(size: 11, weight: .semibold))
            }
            .foregroundColor(page == idx ? pal.accent : pal.text3)
            .frame(maxWidth: .infinity)
        }
    }
}

// MARK: - Connect

struct ConnectView: View {
    let pal: Palette
    @EnvironmentObject var model: ExoModel
    var body: some View {
        VStack(spacing: 24) {
            Text("Connect")
                .font(.system(size: 34, weight: .bold))
                .foregroundColor(pal.text)
                .frame(maxWidth: .infinity, alignment: .leading)
            Card(pal: pal) {
                VStack(spacing: 16) {
                    HStack {
                        Circle()
                            .fill(model.isConnected ? pal.go : pal.text3)
                            .frame(width: 10, height: 10)
                        Text(model.isConnected ? "HipExo-001" : "Scanning…")
                            .foregroundColor(pal.text)
                            .font(.system(size: 18, weight: .semibold))
                        Spacer()
                    }
                    Divider().background(pal.line)
                    Button {
                        model.isConnected.toggle()
                    } label: {
                        Text(model.isConnected ? "Disconnect" : "Pair with HipExo-001")
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 14)
                            .background(model.isConnected ? pal.stop : pal.accent)
                            .foregroundColor(.white)
                            .font(.system(size: 16, weight: .semibold))
                            .cornerRadius(16)
                    }
                }
                .padding(16)
            }
            Spacer()
        }
        .padding(24)
    }
}

// MARK: - Run

struct RunView: View {
    let pal: Palette
    @EnvironmentObject var model: ExoModel
    var body: some View {
        VStack(spacing: 16) {
            HStack {
                Text(model.isConnected ? "HipExo-001" : "Not connected")
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundColor(pal.text3)
                Spacer()
                Text(clockString)
                    .font(.system(size: 14, weight: .semibold).monospacedDigit())
                    .foregroundColor(pal.text)
            }
            HStack(spacing: 12) {
                metricCard(label: "LEFT", value: model.sample.angleL, unit: "deg", color: pal.L)
                metricCard(label: "RIGHT", value: model.sample.angleR, unit: "deg", color: pal.R)
            }
            Card(pal: pal) {
                Chart(buffer: model.ringBuffer, pal: pal)
                    .frame(maxWidth: .infinity)
                    .padding(8)
            }.frame(height: 200)
            Card(pal: pal) {
                VStack(spacing: 14) {
                    HStack {
                        Text("Algorithm").font(.system(size: 12, weight: .semibold)).foregroundColor(pal.text3)
                        Spacer()
                        Picker("", selection: $model.algo) {
                            ForEach(Algo.allCases) { a in Text(a.rawValue).tag(a) }
                        }.tint(pal.accent)
                    }
                    HStack {
                        Text("Max torque").font(.system(size: 12, weight: .semibold)).foregroundColor(pal.text3)
                        Spacer()
                        Text("\(model.maxTorque, specifier: "%.1f") Nm")
                            .font(.system(size: 14, weight: .semibold)).foregroundColor(pal.accent)
                    }
                    Slider(value: $model.maxTorque, in: 0...25, step: 0.5).tint(pal.accent)
                }
                .padding(14)
            }
            Button { model.toggleRun() } label: {
                Text(model.isRunning ? "STOP" : "START")
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 18)
                    .background(model.isRunning ? pal.stop : pal.accent)
                    .foregroundColor(.white)
                    .font(.system(size: 18, weight: .bold))
                    .cornerRadius(20)
            }
            Spacer()
        }
        .padding(24)
    }
    var clockString: String {
        guard let s = model.sessionStart, model.isRunning else { return "00:00" }
        let elapsed = Int(Date().timeIntervalSince(s))
        return String(format: "%02d:%02d  ·  %d cycles", elapsed / 60, elapsed % 60, model.cycleCount)
    }
    func metricCard(label: String, value: Double, unit: String, color: Color) -> some View {
        Card(pal: pal) {
            VStack(alignment: .leading, spacing: 2) {
                Text(label).font(.system(size: 10, weight: .heavy)).foregroundColor(pal.text3).kerning(1.5)
                Text("\(value, specifier: "%+.1f")")
                    .font(.system(size: 36, weight: .light)).foregroundColor(color)
                Text(unit).font(.system(size: 11)).foregroundColor(pal.text3)
            }
            .padding(14)
            .frame(maxWidth: .infinity, alignment: .leading)
        }
    }
}

// MARK: - Chart (light-weight)

struct Chart: View {
    let buffer: [Sample]
    let pal: Palette
    var body: some View {
        GeometryReader { geo in
            let w = geo.size.width; let h = geo.size.height
            Path { p in
                let pts = buffer.enumerated().map { (i, s) -> CGPoint in
                    let x = CGFloat(i) / CGFloat(max(buffer.count - 1, 1)) * w
                    let y = h / 2 - CGFloat(s.angleL) / 50 * (h / 2 - 4)
                    return CGPoint(x: x, y: y)
                }
                p.move(to: pts.first ?? .zero)
                pts.dropFirst().forEach { p.addLine(to: $0) }
            }
            .stroke(pal.L, lineWidth: 2)
            Path { p in
                let pts = buffer.enumerated().map { (i, s) -> CGPoint in
                    let x = CGFloat(i) / CGFloat(max(buffer.count - 1, 1)) * w
                    let y = h / 2 - CGFloat(s.angleR) / 50 * (h / 2 - 4)
                    return CGPoint(x: x, y: y)
                }
                p.move(to: pts.first ?? .zero)
                pts.dropFirst().forEach { p.addLine(to: $0) }
            }
            .stroke(pal.R, lineWidth: 2)
        }
    }
}

// MARK: - Review

struct ReviewView: View {
    let pal: Palette
    @EnvironmentObject var model: ExoModel
    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("Past trials")
                .font(.system(size: 30, weight: .bold))
                .foregroundColor(pal.text)
            ScrollView {
                VStack(spacing: 8) {
                    sectionHeader("Today")
                    trialRow(time: "14:32", duration: "2 min", cycles: "42 cyc", peak: "11.2 Nm")
                    trialRow(time: "13:08", duration: "10 min", cycles: "198 cyc", peak: "10.4 Nm")
                    sectionHeader("Yesterday")
                    trialRow(time: "16:21", duration: "5 min", cycles: "108 cyc", peak: "9.6 Nm")
                }
            }
            Button { /* share */ } label: {
                Text("Share latest CSV…")
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 14)
                    .background(pal.accent)
                    .foregroundColor(.white)
                    .font(.system(size: 15, weight: .semibold))
                    .cornerRadius(14)
            }
        }
        .padding(24)
    }
    func sectionHeader(_ s: String) -> some View {
        Text(s)
            .font(.system(size: 11, weight: .heavy))
            .foregroundColor(pal.text3)
            .kerning(1.5)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.top, 8)
    }
    func trialRow(time: String, duration: String, cycles: String, peak: String) -> some View {
        Card(pal: pal) {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text(time).font(.system(size: 16, weight: .semibold)).foregroundColor(pal.text)
                    Text("\(duration)  ·  \(cycles)  ·  peak \(peak)")
                        .font(.system(size: 12)).foregroundColor(pal.text2)
                }
                Spacer()
                Image(systemName: "chevron.right").foregroundColor(pal.text3)
            }.padding(14)
        }
    }
}

// MARK: - Card

struct Card<Content: View>: View {
    let pal: Palette
    @ViewBuilder var content: Content
    var body: some View {
        content
            .background(pal.card)
            .cornerRadius(18)
            .overlay(RoundedRectangle(cornerRadius: 18).stroke(pal.line, lineWidth: 1))
    }
}
