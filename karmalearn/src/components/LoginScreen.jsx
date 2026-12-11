import React, { useState } from "react";
import { Brain, Lock, Mail, User, AlertCircle, ArrowRight, Shield, Eye, EyeOff } from "lucide-react";
import { COLORS, FONT_HEAD, FONT_BODY, PrimaryButton, GhostButton } from "./common";
import { authApi } from "../api/authApi";

const DEMO_USERS = [
  { name: "Deepak S", username: "kmsenthildeepak@gmail.com", desc: "First-Time Learner · Zero Baseline" },
  { name: "Elakkian S", username: "elakkian@gmail.com", desc: "First-Time Learner · SSS Cadre" },
  { name: "Divya K M", username: "divya@gmail.com", desc: "First-Time Learner · Survey Cadre" },
  { name: "Chandru M", username: "chandru@gmail.com", desc: "First-Time Learner · Tech Cadre" },
  { name: "Velmani", username: "velmani@gmail.com", desc: "First-Time Learner · State DES" },
  { name: "Ajay C P", username: "ajay@gmail.com", desc: "First-Time Learner · ISS Cadre" },
  { name: "Arun Kumar", username: "arun@gmail.com", desc: "Completed Baseline · Senior SO" },
];

export default function LoginScreen({ onLoginSuccess, onAdminLogin }) {
  const [authMode, setAuthMode] = useState("login"); // "login" | "register"
  const [name, setName] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e?.preventDefault();
    if (!username.trim() || !password.trim() || (authMode === "register" && !name.trim())) {
      setError(
        authMode === "register"
          ? "Please enter full name, email, and password (min 6 chars)."
          : "Please enter both username and password."
      );
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const response = authMode === "register"
        ? await authApi.register({ name: name.trim(), username: username.trim(), password: password.trim() })
        : await authApi.login(username.trim(), password.trim());
      if (response && response.token) {
        localStorage.setItem("karmalearn_token", response.token);
        localStorage.setItem("karmalearn_learner_id", response.learnerId);
        onLoginSuccess(response);
      } else {
        setError("Invalid response from authentication service.");
      }
    } catch (err) {
      console.error("Auth failed:", err);
      setError(err.message || "Authentication failed. Please verify your credentials.");
    } finally {
      setLoading(false);
    }
  };

  const handleAdminSignIn = async () => {
    if (!password.trim()) {
      setError("Please enter the administrator password in the form above to access the Admin Dashboard.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const adminUser = username.trim().toLowerCase() === "admin@karmalearn.gov.in"
        ? username.trim()
        : "admin@karmalearn.gov.in";
      const response = await authApi.adminLogin(adminUser, password.trim());
      if (response && response.token) {
        localStorage.setItem("karmalearn_token", response.token);
        localStorage.setItem("karmalearn_learner_id", response.learnerId);
        onAdminLogin(response);
      } else {
        setError("Invalid administrator authentication response.");
      }
    } catch (err) {
      setError(err.message || "Administrator login failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectDemoUser = (demoUsername) => {
    setUsername(demoUsername);
    setPassword("Demo@123");
    setError(null);
  };

  return (
    <div style={{
      minHeight: "100vh",
      width: "100%",
      background: `linear-gradient(180deg, ${COLORS.navyDeep} 0%, ${COLORS.navy} 100%)`,
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      padding: 24,
      boxSizing: "border-box",
    }}>
      {/* Brand Header */}
      <div style={{ textAlign: "center", marginBottom: 28 }}>
        <div style={{
          width: 52,
          height: 52,
          borderRadius: 14,
          background: COLORS.saffron,
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
          marginBottom: 16,
          boxShadow: "0 8px 24px rgba(231, 163, 62, 0.25)",
        }}>
          <Brain size={28} color={COLORS.navyDeep} />
        </div>
        <h1 style={{ fontFamily: FONT_HEAD, fontSize: 34, color: "#fff", margin: 0, fontWeight: 700, letterSpacing: -0.5 }}>
          KarmaLearn
        </h1>
        <p style={{ fontFamily: FONT_BODY, fontSize: 14, color: "#A8B2C4", marginTop: 8, margin: "8px auto 0", maxWidth: 440, lineHeight: 1.5 }}>
          AI-Powered Competency & Capacity Building for India's Official Statistical System (MoSPI)
        </p>
      </div>

      {/* Login Card */}
      <div style={{
        background: "#ffffff",
        borderRadius: 14,
        padding: "32px 36px",
        width: "100%",
        maxWidth: 460,
        boxShadow: "0 20px 50px rgba(0, 0, 0, 0.35)",
        border: `1px solid ${COLORS.line}`,
        boxSizing: "border-box",
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 18 }}>
          <div>
            <h2 style={{ fontFamily: FONT_HEAD, fontSize: 20, color: COLORS.ink, margin: 0, fontWeight: 600 }}>
              {authMode === "register" ? "Create Learner Account" : "Learner Sign In"}
            </h2>
            <p style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.muted, marginTop: 4, marginBottom: 0 }}>
              {authMode === "register"
                ? "Register your official learner account to track competencies."
                : "Enter your official credentials to access your personalized competency dashboard."}
            </p>
          </div>
          <button
            type="button"
            onClick={() => { setAuthMode(authMode === "login" ? "register" : "login"); setError(null); }}
            style={{
              background: "#F0F4FA", border: `1px solid ${COLORS.line}`, borderRadius: 6,
              padding: "6px 10px", fontSize: 12, fontWeight: 600, color: COLORS.navy, cursor: "pointer",
            }}
          >
            {authMode === "login" ? "Register" : "Back to Sign In"}
          </button>
        </div>

        {error && (
          <div style={{
            background: "#FDE8E8",
            border: "1px solid #F8B4B4",
            borderRadius: 8,
            padding: "10px 14px",
            marginBottom: 20,
            display: "flex",
            alignItems: "center",
            gap: 10,
            color: COLORS.rose,
            fontFamily: FONT_BODY,
            fontSize: 13,
          }}>
            <AlertCircle size={18} style={{ flexShrink: 0 }} />
            <span>{error}</span>
          </div>
        )}

        {/* Scoped CSS for login inputs: ensures dark text, soft gray placeholder, light color-scheme */}
        <style>{`
          .login-input {
            color: #111827 !important;
            background-color: #FAFAFA !important;
            color-scheme: light !important;
          }
          .login-input::placeholder {
            color: #9CA3AF !important;
            opacity: 1;
          }
          .login-input:focus {
            border-color: ${COLORS.navy} !important;
            background-color: #FFFFFF !important;
            box-shadow: 0 0 0 2px rgba(16, 27, 52, 0.1);
          }
          .login-input-eye-btn:hover {
            color: #111827 !important;
          }
        `}</style>

        <form onSubmit={handleSubmit}>
          {authMode === "register" && (
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: "block", fontFamily: FONT_BODY, fontSize: 13, fontWeight: 500, color: COLORS.ink, marginBottom: 6 }}>
                Full Name
              </label>
              <div style={{ position: "relative", display: "flex", alignItems: "center" }}>
                <div style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: COLORS.muted, display: "flex", alignItems: "center", pointerEvents: "none" }}>
                  <User size={16} />
                </div>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Priya Nair"
                  required
                  className="login-input"
                  style={{
                    width: "100%",
                    padding: "10px 12px 10px 38px",
                    borderRadius: 8,
                    border: `1px solid ${COLORS.line}`,
                    fontFamily: FONT_BODY,
                    fontSize: 14,
                    outline: "none",
                    boxSizing: "border-box",
                    background: "#FAFAFA",
                    color: "#111827",
                    colorScheme: "light",
                  }}
                />
              </div>
            </div>
          )}

          <div style={{ marginBottom: 16 }}>
            <label style={{ display: "block", fontFamily: FONT_BODY, fontSize: 13, fontWeight: 500, color: COLORS.ink, marginBottom: 6 }}>
              Username / Email
            </label>
            <div style={{ position: "relative", display: "flex", alignItems: "center" }}>
              <div style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: COLORS.muted, display: "flex", alignItems: "center", pointerEvents: "none" }}>
                <Mail size={16} />
              </div>
              <input
                type="email"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="e.g. kmsenthildeepak@gmail.com"
                required
                className="login-input"
                style={{
                  width: "100%",
                  padding: "10px 12px 10px 38px",
                  borderRadius: 8,
                  border: `1px solid ${COLORS.line}`,
                  fontFamily: FONT_BODY,
                  fontSize: 14,
                  outline: "none",
                  boxSizing: "border-box",
                  background: "#FAFAFA",
                  color: "#111827",
                  colorScheme: "light",
                }}
              />
            </div>
          </div>

          <div style={{ marginBottom: 22 }}>
            <label style={{ display: "block", fontFamily: FONT_BODY, fontSize: 13, fontWeight: 500, color: COLORS.ink, marginBottom: 6 }}>
              Password
            </label>
            <div style={{ position: "relative", display: "flex", alignItems: "center" }}>
              <div style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: COLORS.muted, display: "flex", alignItems: "center", pointerEvents: "none" }}>
                <Lock size={16} />
              </div>
              <input
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                required
                className="login-input"
                style={{
                  width: "100%",
                  padding: "10px 42px 10px 38px",
                  borderRadius: 8,
                  border: `1px solid ${COLORS.line}`,
                  fontFamily: FONT_BODY,
                  fontSize: 14,
                  outline: "none",
                  boxSizing: "border-box",
                  background: "#FAFAFA",
                  color: "#111827",
                  colorScheme: "light",
                }}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                title={showPassword ? "Hide password" : "Show password"}
                className="login-input-eye-btn"
                style={{
                  position: "absolute",
                  right: 10,
                  top: "50%",
                  transform: "translateY(-50%)",
                  background: "transparent",
                  border: "none",
                  cursor: "pointer",
                  padding: 6,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  color: COLORS.muted,
                  borderRadius: 4,
                  transition: "color 0.15s ease",
                }}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <PrimaryButton
            type="submit"
            disabled={loading}
            style={{
              width: "100%",
              justifyContent: "center",
              padding: "12px",
              background: COLORS.navy,
              color: "#fff",
              fontSize: 14,
            }}
          >
            {loading
              ? "Authenticating..."
              : (authMode === "register" ? "Register & Start Assessment" : "Sign In to KarmaLearn")}
            {!loading && <ArrowRight size={16} />}
          </PrimaryButton>
        </form>

        {/* Demo Users Section */}
        <div style={{ marginTop: 24, paddingTop: 18, borderTop: `1px solid ${COLORS.line}` }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <span style={{ fontFamily: FONT_BODY, fontSize: 12, fontWeight: 600, color: COLORS.muted, textTransform: "uppercase", letterSpacing: 0.5 }}>
              Demo Learner Accounts
            </span>
            <span style={{ fontFamily: FONT_BODY, fontSize: 11, color: COLORS.teal, fontWeight: 500 }}>
              6 Available
            </span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 180, overflowY: "auto", paddingRight: 4 }}>
            {DEMO_USERS.map((user) => (
              <button
                key={user.username}
                type="button"
                onClick={() => handleSelectDemoUser(user.username)}
                style={{
                  background: username === user.username ? "#F0F4FA" : "#FAFAFA",
                  border: `1px solid ${username === user.username ? COLORS.navy : COLORS.line}`,
                  borderRadius: 6,
                  padding: "6px 10px",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  cursor: "pointer",
                  textAlign: "left",
                  transition: "all 0.15s ease",
                }}
              >
                <div>
                  <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, fontWeight: 600, color: COLORS.ink }}>
                    {user.name}
                  </div>
                  <div style={{ fontFamily: FONT_BODY, fontSize: 11, color: COLORS.muted }}>
                    {user.username}
                  </div>
                </div>
                <div style={{
                  fontFamily: FONT_BODY,
                  fontSize: 10.5,
                  padding: "2px 6px",
                  borderRadius: 4,
                  background: user.username === "arun@gmail.com" ? "#E8F5E9" : "#FFF3E0",
                  color: user.username === "arun@gmail.com" ? COLORS.teal : COLORS.saffron,
                  fontWeight: 600,
                  flexShrink: 0,
                }}>
                  {user.username === "arun@gmail.com" ? "Assessed" : "New · 0%"}
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Administrator Portal Link */}
        <div style={{ marginTop: 18, textAlign: "center" }}>
          <button
            type="button"
            onClick={handleAdminSignIn}
            disabled={loading}
            style={{
              background: "transparent",
              border: "none",
              color: COLORS.muted,
              fontFamily: FONT_BODY,
              fontSize: 12.5,
              cursor: "pointer",
              display: "inline-flex",
              alignItems: "center",
              gap: 6,
              textDecoration: "underline",
            }}
          >
            <Shield size={14} />
            Administrator / Cadre Dashboard
          </button>
        </div>
      </div>

      <p style={{ fontFamily: FONT_BODY, fontSize: 11.5, color: "#7C869A", marginTop: 24, textAlign: "center" }}>
        SIH26101 Prototype · React Frontend · Spring Boot REST API · FastAPI AI Service
      </p>
    </div>
  );
}
