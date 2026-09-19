import React from "react";
import {
  ClipboardCheck, Target, BookOpen, FileUp, TrendingUp, Sparkles, ArrowRight, AlertCircle, CheckCircle2,
} from "lucide-react";
import {
  COLORS, FONT_HEAD, FONT_BODY, Bar1, CompetencyCard, PrimaryButton, GhostButton, ScreenHeader,
} from "./common";

export default function DashboardScreen({ learner, competencies = [], setScreen }) {
  const compList = Array.isArray(competencies) ? competencies : [];
  const overall = compList.length > 0
    ? Math.round(compList.reduce((s, c) => s + (Number(c.score ?? c.value) || 0), 0) / compList.length)
    : 0;

  const learnerName = learner?.name || "Official Learner";
  const firstName = learnerName.split(" ")[0];
  const role = learner?.role || learner?.designation || "Statistical Cadre";
  const designation = learner?.designation || "Statistical Officer";
  const department = learner?.department || "Official Statistics";
  const experience = learner?.experienceYears !== undefined && learner?.experienceYears !== null
    ? `${learner.experienceYears} years`
    : "2 years";

  const isBaselineEstablished = Boolean(learner?.assessmentCompleted);

  return (
    <div>
      <ScreenHeader
        eyebrow="Learner Dashboard"
        title={`Welcome, ${firstName}`}
        subtitle="KarmaLearn continuous competency monitoring and capacity building."
      />

      {/* State 2 Banner: Baseline Not Established */}
      {!isBaselineEstablished && (
        <div style={{
          background: "#FFFBEB",
          border: "1px solid #FCD34D",
          borderRadius: 12,
          padding: "20px 24px",
          marginBottom: 26,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexWrap: "wrap",
          gap: 16,
          boxShadow: "0 4px 12px rgba(245, 158, 11, 0.08)",
        }}>
          <div style={{ maxWidth: 620 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <AlertCircle size={20} color="#D97706" />
              <span style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 700, color: "#92400E", textTransform: "uppercase", letterSpacing: 0.5 }}>
                Action Required · Baseline Not Established
              </span>
            </div>
            <div style={{ fontFamily: FONT_HEAD, fontSize: 17, fontWeight: 600, color: "#78350F", marginBottom: 4 }}>
              Your competency baseline has not been established yet.
            </div>
            <div style={{ fontFamily: FONT_BODY, fontSize: 13, color: "#92400E", lineHeight: 1.5 }}>
              Your profile is registered as <strong>{designation}</strong> ({role}) in <strong>{department}</strong>.
              All competencies currently start at <strong>0%</strong>. Complete your first role-adapted diagnostic assessment to measure your actual baseline and generate personalized learning recommendations.
            </div>
          </div>
          <PrimaryButton
            icon={ClipboardCheck}
            onClick={() => setScreen("assessment")}
            style={{ background: "#D97706", color: "#fff", whiteSpace: "nowrap", padding: "12px 22px" }}
          >
            Start Baseline Assessment
          </PrimaryButton>
        </div>
      )}

      {/* Top Profile & Score Summary */}
      <div style={{ display: "flex", gap: 14, marginBottom: 26, flexWrap: "wrap" }}>
        <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: "16px 20px", flex: "1 1 260px" }}>
          <div style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.teal, fontWeight: 600, marginBottom: 3, textTransform: "uppercase", letterSpacing: 0.4 }}>
            {role}
          </div>
          <div style={{ fontFamily: FONT_HEAD, fontSize: 18, color: COLORS.ink, fontWeight: 600 }}>{learnerName}</div>
          <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted, marginTop: 4 }}>
            {designation} · {department}
          </div>
          <div style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted, marginTop: 2 }}>
            {experience} experience · ID: {learner?.learnerId}
          </div>
        </div>

        <div style={{ background: COLORS.navy, borderRadius: 10, padding: "16px 20px", flex: "1 1 220px", color: "#fff" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
            <span style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: "#B9C0CE" }}>
              Overall Competency Score
            </span>
            {!isBaselineEstablished && (
              <span style={{ fontFamily: FONT_BODY, fontSize: 11, background: "#FFFFFF22", padding: "2px 6px", borderRadius: 4 }}>
                Unmeasured
              </span>
            )}
          </div>
          <div style={{ fontFamily: FONT_HEAD, fontSize: 30, fontWeight: 600 }}>{overall}%</div>
          <Bar1 value={overall} color={isBaselineEstablished ? COLORS.teal : COLORS.saffron} height={6} />
        </div>
      </div>

      {/* Autonomous Cycle Banner */}
      <div style={{
        background: `linear-gradient(135deg, ${COLORS.navy} 0%, #172B56 100%)`,
        borderRadius: 12, padding: "20px 24px", color: "#fff", marginBottom: 28,
        display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 16,
        border: `1px solid ${COLORS.saffron}40`,
      }}>
        <div style={{ maxWidth: 560 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
            <Sparkles size={18} color={COLORS.saffron} />
            <span style={{ fontFamily: FONT_BODY, fontSize: 12, fontWeight: 700, color: COLORS.saffron, textTransform: "uppercase", letterSpacing: 0.5 }}>
              Continuous Learning Cycle
            </span>
          </div>
          <div style={{ fontFamily: FONT_HEAD, fontSize: 17, fontWeight: 600, marginBottom: 4 }}>
            12-Stage Autonomous AI Feedback Loop
          </div>
          <div style={{ fontFamily: FONT_BODY, fontSize: 13, color: "#B9C0CE", lineHeight: 1.4 }}>
            Execute the complete automated cycle from diagnostic assessment to RAG quiz, score update, and reprioritized iGOT/TPAC path for {learnerName}.
          </div>
        </div>
        <PrimaryButton
          icon={ArrowRight}
          onClick={() => setScreen("cycle")}
          style={{ background: COLORS.saffron, color: COLORS.navyDeep, whiteSpace: "nowrap" }}
        >
          Run Complete AI Cycle
        </PrimaryButton>
      </div>

      {/* Competencies Section */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink }}>
          {isBaselineEstablished ? "Your Competencies (Live DB Backend)" : "Cadre Competencies (Initial Zero Baseline)"}
        </div>
        {!isBaselineEstablished && (
          <span style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.saffron, fontWeight: 600 }}>
            Initial Baseline: 0% Demonstrated
          </span>
        )}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12, marginBottom: 28 }}>
        {compList.map((c) => (
          <CompetencyCard
            key={c.competency || c.name}
            name={c.competency || c.name}
            value={c.score ?? c.value ?? 0}
          />
        ))}
      </div>

      {/* Action Buttons */}
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
        <PrimaryButton icon={ClipboardCheck} onClick={() => setScreen("assessment")}>
          {isBaselineEstablished ? "Retake Assessment" : "Start Baseline Assessment"}
        </PrimaryButton>
        <GhostButton icon={Target} onClick={() => setScreen("gaps")}>View Skill Gaps</GhostButton>
        <GhostButton icon={BookOpen} onClick={() => setScreen("learning")}>Recommended Learning</GhostButton>
        <GhostButton icon={FileUp} onClick={() => setScreen("upload")}>Generate Quiz</GhostButton>
        <GhostButton icon={TrendingUp} onClick={() => setScreen("profile")}>My Progress</GhostButton>
      </div>
    </div>
  );
}
