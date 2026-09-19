import React from "react";
import { Brain } from "lucide-react";
import { COLORS, FONT_HEAD, FONT_BODY, PrimaryButton, GhostButton } from "./common";

export default function WelcomeScreen({ onEnter }) {
  return (
    <div style={{
      minHeight: "100vh", width: "100%", background: `linear-gradient(180deg, ${COLORS.navyDeep} 0%, ${COLORS.navy} 100%)`,
      display: "flex", alignItems: "center", justifyContent: "center", flexDirection: "column", padding: 24,
    }}>
      <div style={{ width: 46, height: 46, borderRadius: 11, background: COLORS.saffron, display: "flex", alignItems: "center", justifyContent: "center", marginBottom: 22 }}>
        <Brain size={24} color={COLORS.navyDeep} />
      </div>
      <h1 style={{ fontFamily: FONT_HEAD, fontSize: 38, color: "#fff", margin: 0, letterSpacing: -0.5 }}>KarmaLearn AI</h1>
      <p style={{ fontFamily: FONT_BODY, fontSize: 15, color: "#B9C0CE", marginTop: 10, marginBottom: 42, textAlign: "center", maxWidth: 440 }}>
        AI-powered competency mapping and continuous personalized learning for India's Official Statistical System
      </p>
      <div style={{ display: "flex", gap: 14 }}>
        <PrimaryButton onClick={() => onEnter("learner")} style={{ padding: "13px 26px", background: COLORS.saffron, color: COLORS.navyDeep }}>
          Login as Learner
        </PrimaryButton>
        <GhostButton onClick={() => onEnter("admin")} style={{ padding: "13px 26px", color: "#fff", borderColor: "#ffffff55" }}>
          Login as Administrator
        </GhostButton>
      </div>
      <p style={{ fontFamily: FONT_BODY, fontSize: 11.5, color: "#7C869A", marginTop: 36 }}>
        SIH26101 Prototype · Spring Boot REST Backend (8081) + Python AI Microservice (8000)
      </p>
    </div>
  );
}
