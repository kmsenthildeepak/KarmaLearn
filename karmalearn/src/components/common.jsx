import React from "react";
import { Sparkles, AlertCircle, RefreshCw } from "lucide-react";

export const COLORS = {
  navy: "#101B34",
  navyDeep: "#0A1428",
  saffron: "#E7A33E",
  teal: "#1F7A5C",
  rose: "#B4483A",
  paper: "#F6F5F1",
  line: "#E1DFD6",
  ink: "#161B22",
  muted: "#5B6472",
};

export const FONT_HEAD = "'Space Grotesk', 'Segoe UI', sans-serif";
export const FONT_BODY = "'Inter', 'Segoe UI', sans-serif";

export function gapColor(gap) {
  if (gap >= 25) return COLORS.rose;
  if (gap >= 10) return COLORS.saffron;
  return COLORS.teal;
}

export function priorityBadgeStyle(priority = "LOW") {
  const p = (priority || "").toUpperCase();
  if (p === "HIGH") {
    return { color: COLORS.rose, background: "#B4483A18", border: "1px solid #B4483A30" };
  }
  if (p === "MEDIUM") {
    return { color: COLORS.saffron, background: "#E7A33E20", border: "1px solid #E7A33E30" };
  }
  return { color: COLORS.teal, background: "#1F7A5C18", border: "1px solid #1F7A5C30" };
}

export function Bar1({ value = 0, color = COLORS.navy, height = 8 }) {
  const clamped = Math.max(0, Math.min(100, Math.round(Number(value) || 0)));
  return (
    <div style={{ background: "#E9E7DE", borderRadius: 99, height, width: "100%", overflow: "hidden" }}>
      <div style={{ width: `${clamped}%`, height: "100%", background: color, borderRadius: 99, transition: "width .5s ease" }} />
    </div>
  );
}

export function CompetencyCard({ name, value = 0 }) {
  const numVal = Math.round(Number(value) || 0);
  return (
    <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: "16px 18px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
        <span style={{ fontFamily: FONT_BODY, fontSize: 14, color: COLORS.ink, fontWeight: 500 }}>{name}</span>
        <span style={{ fontFamily: FONT_HEAD, fontSize: 15, fontWeight: 600, color: COLORS.navy }}>{numVal}%</span>
      </div>
      <Bar1 value={numVal} color={numVal < 45 ? COLORS.rose : numVal < 65 ? COLORS.saffron : COLORS.teal} />
    </div>
  );
}

export function PrimaryButton({ children, onClick, icon: Icon, style, disabled }) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      style={{
        background: disabled ? "#8E98A8" : COLORS.navy,
        color: "#fff",
        border: "none",
        borderRadius: 8,
        padding: "11px 20px",
        fontFamily: FONT_BODY,
        fontSize: 14,
        fontWeight: 600,
        display: "inline-flex",
        alignItems: "center",
        gap: 8,
        cursor: disabled ? "not-allowed" : "pointer",
        opacity: disabled ? 0.7 : 1,
        transition: "all .2s ease",
        ...style,
      }}
    >
      {Icon && <Icon size={16} />} {children}
    </button>
  );
}

export function GhostButton({ children, onClick, icon: Icon, style, disabled }) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      style={{
        background: "transparent",
        color: disabled ? "#8E98A8" : COLORS.navy,
        border: `1px solid ${disabled ? "#8E98A8" : COLORS.navy}`,
        borderRadius: 8,
        padding: "10px 18px",
        fontFamily: FONT_BODY,
        fontSize: 14,
        fontWeight: 600,
        display: "inline-flex",
        alignItems: "center",
        gap: 8,
        cursor: disabled ? "not-allowed" : "pointer",
        opacity: disabled ? 0.7 : 1,
        transition: "all .2s ease",
        ...style,
      }}
    >
      {Icon && <Icon size={16} />} {children}
    </button>
  );
}

export function ScreenHeader({ eyebrow, title, subtitle }) {
  return (
    <div style={{ marginBottom: 26 }}>
      {eyebrow && (
        <div style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.saffron, fontWeight: 600, marginBottom: 6 }}>
          {eyebrow}
        </div>
      )}
      <h1 style={{ fontFamily: FONT_HEAD, fontSize: 28, color: COLORS.ink, margin: 0 }}>{title}</h1>
      {subtitle && (
        <p style={{ fontFamily: FONT_BODY, fontSize: 14.5, color: COLORS.muted, marginTop: 8, maxWidth: 640 }}>
          {subtitle}
        </p>
      )}
    </div>
  );
}

export function AILoadingLine({ text }) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: 10,
        background: "#101B3410",
        border: `1px dashed ${COLORS.navy}55`,
        borderRadius: 8,
        padding: "12px 16px",
        marginBottom: 20,
      }}
    >
      <Sparkles size={16} color={COLORS.navy} />
      <span style={{ fontFamily: FONT_BODY, fontSize: 13.5, color: COLORS.navy, fontWeight: 500 }}>{text}</span>
    </div>
  );
}

export function ErrorAlert({ message, onRetry }) {
  if (!message) return null;
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 12,
        background: "#B4483A14",
        border: `1px solid ${COLORS.rose}40`,
        borderRadius: 8,
        padding: "12px 16px",
        marginBottom: 20,
        color: COLORS.rose,
        fontFamily: FONT_BODY,
        fontSize: 13.5,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <AlertCircle size={16} />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          style={{
            background: "transparent",
            border: `1px solid ${COLORS.rose}60`,
            color: COLORS.rose,
            borderRadius: 6,
            padding: "4px 10px",
            fontSize: 12,
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            gap: 4,
          }}
        >
          <RefreshCw size={12} /> Retry
        </button>
      )}
    </div>
  );
}
