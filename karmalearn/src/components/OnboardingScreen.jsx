import React, { useState } from "react";
import { Brain, User, Award, Building, Briefcase, Calendar, ArrowRight, AlertCircle, CheckCircle2, LogOut } from "lucide-react";
import { COLORS, FONT_HEAD, FONT_BODY, PrimaryButton } from "./common";
import { learnerApi } from "../api/learnerApi";

const ROLE_CONFIG = {
  "Indian Statistical Service (ISS)": {
    designations: [
      "Assistant Director (Statistics)",
      "Deputy Director (Statistics)",
      "Director (Statistics)",
      "Other ISS Statistical Officer",
    ],
    departments: [
      "Economic Statistics Division (ESD)",
      "National Accounts Division (NAD)",
      "Price Statistics Division (PSD)",
      "Coordination & Policy Division",
      "Administrative Statistics & Policy Division (ASPD)",
      "Other Government Statistical Unit",
    ],
    hint: "Senior statistical cadre responsible for macroeconomic policy, national accounts, and high-level statistical administration.",
  },
  "Subordinate Statistical Service (SSS)": {
    designations: [
      "Junior Statistical Officer (JSO)",
      "Senior Statistical Officer (SSO)",
      "Other SSS Statistical Officer",
    ],
    departments: [
      "Field Operations Division (FOD)",
      "Household Survey Division (HSD)",
      "Economic Statistics Division (ESD)",
      "Price Statistics Division (PSD)",
      "Other Government Statistical Unit",
    ],
    hint: "Operational civil service cadre conducting large-scale nationwide surveys, CAPI data collection, and preliminary compilation.",
  },
  "State Directorate of Economics & Statistics (State DES)": {
    designations: [
      "Statistical Officer",
      "Assistant Director (Statistics)",
      "Deputy Director (Statistics)",
      "Director (Statistics)",
      "Other State DES Statistical Officer",
    ],
    departments: [
      "State Directorate of Economics & Statistics (State DES)",
      "District Statistical Office (DSO)",
      "State Planning & Development Unit",
    ],
    hint: "State-level statistical administration compiling Gross State Domestic Product (GSDP), district indicators, and local surveys.",
  },
  "Data Scientist / Technical Officer": {
    designations: [
      "Data Scientist",
      "Technical Officer",
      "Data Analyst",
      "AI/ML Technical Officer",
    ],
    departments: [
      "Data Analytics & IT Division",
      "Data Informatics & Innovation Division (DIID)",
      "Big Data & Advanced Analytics Unit",
    ],
    hint: "Specialized technical cadre building automated statistical ETL pipelines, microdata analytics dashboards, and AI/ML workflows.",
  },
  "Survey Field Officer": {
    designations: [
      "Field Statistical Officer",
      "Survey Officer",
      "Senior Survey Officer",
      "Field Supervisor",
    ],
    departments: [
      "Field Operations Division (FOD)",
      "Household Survey Division (HSD)",
      "Survey Listing & Enumeration Cell",
      "State DES Field Unit",
    ],
    hint: "Field investigator and supervisory cadre responsible for survey schedule administration, mobile CAPI enumeration, and sample audits.",
  },
  "Director / Joint Director": {
    designations: [
      "Director (Statistics)",
      "Joint Director",
      "Director / Joint Director (Statistics)",
    ],
    departments: [
      "Coordination & Policy Division",
      "National Accounts Division (NAD)",
      "Economic Statistics Division (ESD)",
      "Price Statistics Division (PSD)",
      "Field Operations Division (FOD)",
    ],
    hint: "Executive civil service leadership overseeing strategic statistical policy, inter-ministerial coordination, and national release calendars.",
  },
};

export default function OnboardingScreen({ learner, onOnboardingComplete, onLogout }) {
  const [role, setRole] = useState("");
  const [designation, setDesignation] = useState("");
  const [department, setDepartment] = useState("");
  const [experienceYears, setExperienceYears] = useState(2);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const activeRoleConfig = ROLE_CONFIG[role];

  const handleRoleChange = (newRole) => {
    setRole(newRole);
    // Clear dependent selections when role changes to prevent invalid state
    setDesignation("");
    setDepartment("");
    setError(null);
  };

  const expNum = Number(experienceYears);
  const isFormValid = Boolean(
    role &&
    designation &&
    department &&
    experienceYears !== "" &&
    !isNaN(expNum) &&
    Number.isInteger(expNum) &&
    expNum >= 0 &&
    expNum <= 50
  );

  const handleSubmit = async (e) => {
    e?.preventDefault();
    if (!role) {
      setError("Please select your Cadre / Functional Role.");
      return;
    }
    if (!designation) {
      setError("Please select your Designation.");
      return;
    }
    if (!department) {
      setError("Please select your Department / Division.");
      return;
    }
    const expStr = String(experienceYears).trim();
    if (expStr === "") {
      setError("Please enter your relevant statistical experience (years).");
      return;
    }
    const parsedExp = Number(expStr);
    if (isNaN(parsedExp) || !Number.isInteger(parsedExp) || parsedExp < 0 || parsedExp > 50) {
      setError("Please enter valid years of experience (integer between 0 and 50).");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const payload = {
        role,
        designation,
        department,
        experienceYears: parsedExp,
      };

      const updatedLearner = await learnerApi.completeOnboarding(learner.learnerId, payload);
      onOnboardingComplete(updatedLearner);
    } catch (err) {
      console.error("Onboarding failed:", err);
      let displayMsg = err.message || "Failed to establish profile baseline. Please try again.";
      if (err.details && err.details.errors && typeof err.details.errors === "object") {
        displayMsg = Object.values(err.details.errors).join(" · ");
      }
      setError(displayMsg);
    } finally {
      setLoading(false);
    }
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
      padding: 32,
      boxSizing: "border-box",
    }}>
      {/* Top Navigation Bar with MoSPI Badge and Sign Out Action */}
      <div style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        width: "100%",
        maxWidth: 620,
        marginBottom: 16,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <div style={{
            width: 28,
            height: 28,
            borderRadius: 7,
            background: COLORS.saffron,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}>
            <Brain size={16} color={COLORS.navyDeep} />
          </div>
          <span style={{ fontFamily: FONT_HEAD, fontSize: 16, fontWeight: 700, color: "#ffffff" }}>
            KarmaLearn <span style={{ fontSize: 12, color: "#A8B2C4", fontWeight: 400 }}>· Official MoSPI Portal</span>
          </span>
        </div>

        {onLogout && (
          <button
            type="button"
            onClick={onLogout}
            style={{
              background: "rgba(255, 255, 255, 0.08)",
              border: "1px solid rgba(255, 255, 255, 0.18)",
              borderRadius: 6,
              padding: "7px 12px",
              color: "#E2E8F0",
              fontFamily: FONT_BODY,
              fontSize: 12.5,
              fontWeight: 500,
              cursor: "pointer",
              display: "inline-flex",
              alignItems: "center",
              gap: 6,
              transition: "all 0.15s ease",
            }}
          >
            <LogOut size={14} />
            Sign Out / Switch Account
          </button>
        )}
      </div>

      <div style={{
        background: "#ffffff",
        borderRadius: 16,
        padding: "36px 42px",
        width: "100%",
        maxWidth: 620,
        boxShadow: "0 20px 50px rgba(0, 0, 0, 0.4)",
        border: `1px solid ${COLORS.line}`,
        boxSizing: "border-box",
      }}>
        {/* Scoped CSS for Onboarding Form Controls */}
        <style>{`
          .onboarding-select {
            width: 100%;
            padding: 10px 12px;
            border-radius: 8px;
            border: 1px solid ${COLORS.line};
            font-family: ${FONT_BODY};
            font-size: 14px;
            outline: none;
            background-color: #ffffff !important;
            color-scheme: light !important;
            color: #111827 !important;
            box-sizing: border-box;
            cursor: pointer;
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
          }
          .onboarding-select.is-placeholder {
            color: #9CA3AF !important;
          }
          .onboarding-select:disabled {
            background-color: #F3F4F6 !important;
            color: #9CA3AF !important;
            cursor: not-allowed;
            border-color: #E5E7EB !important;
          }
          .onboarding-select:focus {
            border-color: ${COLORS.navy} !important;
            box-shadow: 0 0 0 2px rgba(16, 27, 52, 0.12);
          }
          .onboarding-select option {
            color: #111827 !important;
            background-color: #ffffff !important;
            font-size: 14px;
            padding: 4px 8px;
          }
          .onboarding-select option[value=""] {
            color: #9CA3AF !important;
          }
          .onboarding-input {
            width: 100%;
            padding: 10px 12px;
            border-radius: 8px;
            border: 1px solid ${COLORS.line};
            font-family: ${FONT_BODY};
            font-size: 14px;
            outline: none;
            background-color: #ffffff !important;
            color: #111827 !important;
            color-scheme: light !important;
            box-sizing: border-box;
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
          }
          .onboarding-input::placeholder {
            color: #9CA3AF !important;
            opacity: 1;
          }
          .onboarding-input:focus {
            border-color: ${COLORS.navy} !important;
            box-shadow: 0 0 0 2px rgba(16, 27, 52, 0.12);
          }
        `}</style>

        {/* Header */}
        <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 20 }}>
          <div style={{
            width: 46,
            height: 46,
            borderRadius: 12,
            background: COLORS.saffron,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            boxShadow: "0 4px 14px rgba(231, 163, 62, 0.2)",
          }}>
            <Award size={24} color={COLORS.navyDeep} />
          </div>
          <div>
            <h1 style={{ fontFamily: FONT_HEAD, fontSize: 22, color: COLORS.ink, margin: 0, fontWeight: 700 }}>
              Learner Profile Setup
            </h1>
            <p style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.muted, margin: "3px 0 0" }}>
              Establish your civil service cadre benchmark and initialize your competency baseline.
            </p>
          </div>
        </div>

        {/* Read-Only Account Identity */}
        <div style={{
          background: "#F8F9FB",
          border: `1px solid ${COLORS.line}`,
          borderRadius: 10,
          padding: "14px 18px",
          marginBottom: 24,
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 12,
        }}>
          <div>
            <span style={{ fontFamily: FONT_BODY, fontSize: 11, fontWeight: 600, color: COLORS.muted, textTransform: "uppercase" }}>
              Learner Name
            </span>
            <div style={{ fontFamily: FONT_HEAD, fontSize: 14, fontWeight: 600, color: COLORS.navy, marginTop: 2 }}>
              {learner?.name || "Official Learner"}
            </div>
          </div>
          <div>
            <span style={{ fontFamily: FONT_BODY, fontSize: 11, fontWeight: 600, color: COLORS.muted, textTransform: "uppercase" }}>
              Username / Account
            </span>
            <div style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.ink, marginTop: 2 }}>
              {learner?.username || learner?.learnerId}
            </div>
          </div>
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

        <form onSubmit={handleSubmit}>
          {/* 1. Role / Cadre */}
          <div style={{ marginBottom: 18 }}>
            <label style={{ display: "block", fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 6 }}>
              1. Select Cadre / Functional Role *
            </label>
            <select
              value={role}
              onChange={(e) => handleRoleChange(e.target.value)}
              className={`onboarding-select ${!role ? "is-placeholder" : ""}`}
              style={{
                color: !role ? "#9CA3AF" : "#111827",
                colorScheme: "light",
              }}
            >
              <option value="" style={{ color: "#9CA3AF", background: "#ffffff" }}>
                -- Choose Cadre / Role --
              </option>
              {Object.keys(ROLE_CONFIG).map((r) => (
                <option key={r} value={r} style={{ color: "#111827", background: "#ffffff" }}>
                  {r}
                </option>
              ))}
            </select>
            {activeRoleConfig && (
              <p style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted, marginTop: 5, fontStyle: "italic" }}>
                {activeRoleConfig.hint}
              </p>
            )}
          </div>

          {/* 2. Designation (Dependent) */}
          <div style={{ marginBottom: 18 }}>
            <label style={{ display: "block", fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 6 }}>
              2. Designation *
            </label>
            <select
              value={designation}
              disabled={!role}
              onChange={(e) => setDesignation(e.target.value)}
              className={`onboarding-select ${!designation ? "is-placeholder" : ""}`}
              style={{
                color: !role ? "#9CA3AF" : (!designation ? "#9CA3AF" : "#111827"),
                colorScheme: "light",
              }}
            >
              <option value="" style={{ color: "#9CA3AF", background: "#ffffff" }}>
                {!role ? "-- Select Cadre First --" : "-- Select Designation --"}
              </option>
              {activeRoleConfig?.designations.map((d) => (
                <option key={d} value={d} style={{ color: "#111827", background: "#ffffff" }}>
                  {d}
                </option>
              ))}
            </select>
          </div>

          {/* 3. Department / Division (Dependent) */}
          <div style={{ marginBottom: 18 }}>
            <label style={{ display: "block", fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 6 }}>
              3. Department / Division *
            </label>
            <select
              value={department}
              disabled={!role}
              onChange={(e) => setDepartment(e.target.value)}
              className={`onboarding-select ${!department ? "is-placeholder" : ""}`}
              style={{
                color: !role ? "#9CA3AF" : (!department ? "#9CA3AF" : "#111827"),
                colorScheme: "light",
              }}
            >
              <option value="" style={{ color: "#9CA3AF", background: "#ffffff" }}>
                {!role ? "-- Select Cadre First --" : "-- Select Division --"}
              </option>
              {activeRoleConfig?.departments.map((dep) => (
                <option key={dep} value={dep} style={{ color: "#111827", background: "#ffffff" }}>
                  {dep}
                </option>
              ))}
            </select>
          </div>

          {/* 4. Years of Experience */}
          <div style={{ marginBottom: 24 }}>
            <label style={{ display: "block", fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 6 }}>
              4. Relevant Statistical Experience (Years) *
            </label>
            <input
              type="number"
              min="0"
              max="50"
              value={experienceYears}
              onChange={(e) => setExperienceYears(e.target.value)}
              placeholder="e.g. 3"
              className="onboarding-input"
              style={{
                color: "#111827",
                colorScheme: "light",
              }}
            />
            <p style={{ fontFamily: FONT_BODY, fontSize: 11.5, color: COLORS.muted, marginTop: 4 }}>
              Used by AI to calibrate assessment blueprint difficulty distribution.
            </p>
          </div>

          {/* Baseline Explainer Callout */}
          <div style={{
            background: "#EFF6FF",
            border: "1px solid #BFDBFE",
            borderRadius: 8,
            padding: "12px 14px",
            marginBottom: 24,
            display: "flex",
            alignItems: "flex-start",
            gap: 10,
          }}>
            <CheckCircle2 size={18} color="#1D4ED8" style={{ flexShrink: 0, marginTop: 2 }} />
            <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: "#1E40AF", lineHeight: 1.45 }}>
              <strong>Zero-Baseline Intelligence Principle:</strong> KarmaLearn starts with <strong>0% demonstrated competency</strong>. Your initial assessment will calibrate your personalized learning path.
            </div>
          </div>

          <PrimaryButton
            type="submit"
            disabled={loading || !isFormValid}
            style={{
              width: "100%",
              justifyContent: "center",
              padding: "13px",
              background: COLORS.navy,
              color: "#fff",
              fontSize: 14,
            }}
          >
            {loading ? "Establishing Baseline..." : "Establish My Baseline"}
            {!loading && <ArrowRight size={16} />}
          </PrimaryButton>
        </form>
      </div>
    </div>
  );
}
