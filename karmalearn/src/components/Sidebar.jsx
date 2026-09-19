import React from "react";
import {
  LayoutDashboard, ClipboardCheck, Target, BookOpen, FileUp,
  Brain, TrendingUp, ShieldCheck, Sparkles, RotateCcw, LogOut,
} from "lucide-react";
import { COLORS, FONT_HEAD, FONT_BODY } from "./common";

const LEARNER_NAV = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "assessment", label: "Skill Assessment", icon: ClipboardCheck },
  { id: "gaps", label: "Competency Gaps", icon: Target },
  { id: "learning", label: "Learning Path", icon: BookOpen },
  { id: "upload", label: "AI Quiz Generator", icon: FileUp },
  { id: "profile", label: "Competency Profile", icon: TrendingUp },
  { id: "cycle", label: "Complete AI Cycle", icon: Sparkles, highlight: true },
];

const ADMIN_NAV = [{ id: "admin", label: "Admin Overview", icon: ShieldCheck }];

export default function Sidebar({ role, screen, setScreen, onSwitchRole, learner, onLogout }) {
  const items = role === "admin" ? ADMIN_NAV : LEARNER_NAV;

  return (
    <div style={{
      width: 240, minHeight: "100vh", background: COLORS.navyDeep, color: "#fff",
      display: "flex", flexDirection: "column", padding: "22px 16px", flexShrink: 0,
      boxSizing: "border-box",
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 9, marginBottom: 22, padding: "0 6px" }}>
        <div style={{ width: 28, height: 28, borderRadius: 7, background: COLORS.saffron, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <Brain size={16} color={COLORS.navyDeep} />
        </div>
        <div>
          <span style={{ fontFamily: FONT_HEAD, fontSize: 16.5, fontWeight: 600 }}>KarmaLearn AI</span>
          <div style={{ fontSize: 10, color: "#7C869A", fontWeight: 500 }}>SIH26101 Prototype</div>
        </div>
      </div>

      {learner && role === "learner" && (
        <div style={{
          background: "#ffffff0c", border: "1px solid #ffffff15", borderRadius: 8,
          padding: "10px 12px", marginBottom: 18,
        }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: "#fff" }}>{learner.name || "Official Learner"}</div>
          <div style={{ fontSize: 11, color: COLORS.saffron, marginTop: 2, fontWeight: 500 }}>
            {learner.role || learner.designation || "Statistical Cadre"}
          </div>
          <div style={{ fontSize: 10.5, color: "#8E98A8", marginTop: 1 }}>
            {learner.designation || "Officer"}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 8 }}>
            <span style={{ width: 7, height: 7, borderRadius: "50%", background: "#1F7A5C" }} />
            <span style={{ fontSize: 10, color: "#9EAAAF" }}>Spring Boot 8081 Connected</span>
          </div>
        </div>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
        {items.map((it) => {
          const active = screen === it.id;
          return (
            <button
              key={it.id}
              onClick={() => setScreen(it.id)}
              style={{
                display: "flex", alignItems: "center", gap: 10, padding: "10px 12px",
                borderRadius: 7, border: "none", cursor: "pointer", textAlign: "left",
                background: active
                  ? (it.highlight ? `${COLORS.saffron}30` : "#ffffff14")
                  : (it.highlight ? `${COLORS.saffron}10` : "transparent"),
                color: active ? (it.highlight ? COLORS.saffron : "#fff") : (it.highlight ? COLORS.saffron : "#B9C0CE"),
                fontFamily: FONT_BODY, fontSize: 13.5,
                fontWeight: active ? 600 : 500,
                transition: "background .15s ease",
              }}
            >
              <it.icon size={16} />
              <span>{it.label}</span>
              {it.highlight && (
                <span style={{
                  marginLeft: "auto", fontSize: 9.5, background: COLORS.saffron, color: COLORS.navyDeep,
                  fontWeight: 700, padding: "2px 6px", borderRadius: 4, textTransform: "uppercase"
                }}>
                  Demo
                </span>
              )}
            </button>
          );
        })}
      </div>

      <div style={{ marginTop: "auto", paddingTop: 16, borderTop: "1px solid #ffffff1f", display: "flex", flexDirection: "column", gap: 8 }}>
        <button
          onClick={onSwitchRole}
          style={{
            display: "flex", alignItems: "center", gap: 9, padding: "9px 12px", width: "100%",
            borderRadius: 7, border: "1px solid #ffffff2c", background: "transparent",
            color: "#B9C0CE", fontFamily: FONT_BODY, fontSize: 12.5, cursor: "pointer",
          }}
        >
          <RotateCcw size={14} /> Switch to {role === "admin" ? "Learner" : "Admin"} view
        </button>

        {onLogout && (
          <button
            onClick={onLogout}
            style={{
              display: "flex", alignItems: "center", gap: 9, padding: "9px 12px", width: "100%",
              borderRadius: 7, border: "1px solid #B4483A50", background: "#B4483A15",
              color: "#F87171", fontFamily: FONT_BODY, fontSize: 12.5, cursor: "pointer",
            }}
          >
            <LogOut size={14} /> Logout
          </button>
        )}
      </div>
    </div>
  );
}
