import React, { useState, useEffect } from "react";
import { learnerApi } from "./api/learnerApi";
import { authApi } from "./api/authApi";
import { COLORS, FONT_BODY } from "./components/common";
import Sidebar from "./components/Sidebar";
import LoginScreen from "./components/LoginScreen";
import OnboardingScreen from "./components/OnboardingScreen";
import DashboardScreen from "./components/DashboardScreen";
import AssessmentScreen from "./components/AssessmentScreen";
import GapAnalysisScreen from "./components/GapAnalysisScreen";
import LearningScreen from "./components/LearningScreen";
import UploadScreen from "./components/UploadScreen";
import QuizScreen from "./components/QuizScreen";
import ResultScreen from "./components/ResultScreen";
import ProfileScreen from "./components/ProfileScreen";
import CycleScreen from "./components/CycleScreen";
import AdminScreen from "./components/AdminScreen";

export default function KarmaLearnApp() {
  const [loggedIn, setLoggedIn] = useState(false);
  const [role, setRole] = useState("learner");
  const [screen, setScreen] = useState("dashboard");
  const [authChecking, setAuthChecking] = useState(true);

  // Authoritative Learner ID from localStorage or default
  const [learnerId, setLearnerId] = useState(() => {
    return localStorage.getItem("karmalearn_learner_id") || "LEARNER-DEEPAK-001";
  });

  // Authoritative Database-backed state
  const [learner, setLearner] = useState(null);
  const [competencies, setCompetencies] = useState([]);
  const [baselineCompetencies, setBaselineCompetencies] = useState([]);

  // Pipeline Inter-screen data transfer
  const [gapsData, setGapsData] = useState(null);
  const [documentData, setDocumentData] = useState(null);
  const [quizResult, setQuizResult] = useState(null);

  // Check existing session on mount
  useEffect(() => {
    checkSession();
  }, []);

  const checkSession = async () => {
    const token = localStorage.getItem("karmalearn_token");
    if (!token) {
      setAuthChecking(false);
      return;
    }

    try {
      const me = await authApi.getMe();
      if (me && me.learnerId) {
        setLearner(me);
        setLearnerId(me.learnerId);
        setLoggedIn(true);
        if (me.role === "ADMIN") {
          setRole("admin");
          setScreen("admin");
        } else {
          setRole("learner");
          await loadLearnerCompetencies(me.learnerId);
        }
      } else {
        handleLogout();
      }
    } catch (err) {
      console.warn("Session check failed, clearing session:", err);
      handleLogout();
    } finally {
      setAuthChecking(false);
    }
  };

  const loadLearnerData = async (id) => {
    try {
      localStorage.setItem("karmalearn_learner_id", id);
      const [learnerRes, compRes] = await Promise.all([
        learnerApi.getLearner(id),
        learnerApi.getCompetencies(id),
      ]);
      setLearner(learnerRes);
      setCompetencies(compRes || []);
      if (baselineCompetencies.length === 0 && compRes && compRes.length > 0) {
        setBaselineCompetencies(compRes);
      }
    } catch (err) {
      console.error("Failed to fetch learner from Spring Boot backend:", err);
    }
  };

  const loadLearnerCompetencies = async (id) => {
    try {
      const compRes = await learnerApi.getCompetencies(id);
      setCompetencies(compRes || []);
      if (baselineCompetencies.length === 0 && compRes && compRes.length > 0) {
        setBaselineCompetencies(compRes);
      }
    } catch (err) {
      console.error("Failed to load competencies:", err);
    }
  };

  const refreshCompetencies = async () => {
    if (!learnerId) return;
    try {
      const compRes = await learnerApi.getCompetencies(learnerId);
      if (compRes) {
        setCompetencies(compRes);
      }
      // Re-fetch learner to sync assessmentCompleted status
      const updatedLearner = await learnerApi.getLearner(learnerId);
      if (updatedLearner) {
        setLearner(updatedLearner);
      }
    } catch (err) {
      console.error("Failed to refresh competencies:", err);
    }
  };

  const handleLoginSuccess = async (authResponse) => {
    setLearner(authResponse);
    setLearnerId(authResponse.learnerId);
    setLoggedIn(true);
    setRole("learner");
    setScreen("dashboard");
    await loadLearnerCompetencies(authResponse.learnerId);
  };

  const handleAdminLogin = (authResponse) => {
    if (authResponse) {
      setLearner(authResponse);
      setLearnerId(authResponse.learnerId || "ADMIN-001");
    }
    setRole("admin");
    setScreen("admin");
    setLoggedIn(true);
  };

  const handleLogout = async () => {
    await authApi.logout();
    localStorage.removeItem("karmalearn_quiz_id");
    setLoggedIn(false);
    setLearner(null);
    setCompetencies([]);
    setBaselineCompetencies([]);
    setGapsData(null);
    setDocumentData(null);
    setQuizResult(null);
    setScreen("dashboard");
    setRole("learner");
  };

  const handleOnboardingComplete = async (updatedLearner) => {
    setLearner(updatedLearner);
    setLearnerId(updatedLearner.learnerId);
    // Convert competencies map from response to list format for cards
    if (updatedLearner.competencies) {
      const list = Object.entries(updatedLearner.competencies).map(([k, v]) => ({
        competency: k,
        score: v,
      }));
      setCompetencies(list);
      if (baselineCompetencies.length === 0) {
        setBaselineCompetencies(list);
      }
    } else {
      await loadLearnerCompetencies(updatedLearner.learnerId);
    }
    setScreen("dashboard");
  };

  const handleAssessmentComplete = async (result) => {
    await refreshCompetencies();
  };

  const handleGapsAnalyzed = (res) => {
    setGapsData(res);
  };

  const handleDocumentAnalyzed = (res) => {
    setDocumentData(res);
    setQuizResult(null);
  };

  const handleUploadReset = () => {
    setDocumentData(null);
    setQuizResult(null);
  };

  const handleQuizFinish = (evalResult) => {
    setQuizResult(evalResult);
    setScreen("result");
  };

  const handleProfileUpdate = async (afterScore, compName) => {
    await refreshCompetencies();
    setScreen("profile");
  };

  const handleCycleComplete = async (cycleRes) => {
    await refreshCompetencies();
  };

  if (authChecking) {
    return (
      <div style={{
        minHeight: "100vh",
        background: COLORS.navyDeep,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "#fff",
        fontFamily: FONT_BODY,
        fontSize: 14,
      }}>
        Initializing KarmaLearn Civil Service Platform...
      </div>
    );
  }

  // Not Authenticated -> Login Screen
  if (!loggedIn) {
    return (
      <div style={{ fontFamily: FONT_BODY }}>
        <LoginScreen
          onLoginSuccess={handleLoginSuccess}
          onAdminLogin={handleAdminLogin}
        />
      </div>
    );
  }

  // Authenticated Learner without completed profile -> Onboarding Screen
  if (role === "learner" && learner && !learner.profileCompleted) {
    return (
      <div style={{ fontFamily: FONT_BODY }}>
        <OnboardingScreen
          learner={learner}
          onOnboardingComplete={handleOnboardingComplete}
          onLogout={handleLogout}
        />
      </div>
    );
  }

  // Main Application Content
  let content;
  if (role === "admin") {
    content = <AdminScreen />;
  } else {
    switch (screen) {
      case "dashboard":
        content = (
          <DashboardScreen
            learner={learner}
            competencies={competencies}
            setScreen={setScreen}
          />
        );
        break;

      case "assessment":
        content = (
          <AssessmentScreen
            learnerId={learnerId}
            setScreen={setScreen}
            onAssessmentComplete={handleAssessmentComplete}
          />
        );
        break;

      case "gaps":
        content = (
          <GapAnalysisScreen
            learnerId={learnerId}
            learner={learner}
            setScreen={setScreen}
            onGapsAnalyzed={handleGapsAnalyzed}
          />
        );
        break;

      case "learning":
        content = (
          <LearningScreen
            learnerId={learnerId}
            gapsData={gapsData}
            setScreen={setScreen}
          />
        );
        break;

      case "upload":
        content = (
          <UploadScreen
            learnerId={learnerId}
            setScreen={setScreen}
            onDocumentAnalyzed={handleDocumentAnalyzed}
            onUploadReset={handleUploadReset}
          />
        );
        break;

      case "quiz":
        content = (
          <QuizScreen
            learnerId={learnerId}
            documentData={documentData}
            setScreen={setScreen}
            onFinish={handleQuizFinish}
          />
        );
        break;

      case "result":
        content = (
          <ResultScreen
            quizResult={quizResult}
            onUpdateProfile={handleProfileUpdate}
            setScreen={setScreen}
          />
        );
        break;

      case "profile":
        content = (
          <ProfileScreen
            baselineCompetencies={baselineCompetencies}
            competencies={competencies}
            onRefresh={refreshCompetencies}
          />
        );
        break;

      case "cycle":
        content = (
          <CycleScreen
            learnerId={learnerId}
            onCycleComplete={handleCycleComplete}
          />
        );
        break;

      default:
        content = (
          <DashboardScreen
            learner={learner}
            competencies={competencies}
            setScreen={setScreen}
          />
        );
    }
  }

  return (
    <div style={{ display: "flex", minHeight: "100vh", background: COLORS.paper, fontFamily: FONT_BODY }}>
      <Sidebar
        role={role}
        screen={role === "admin" ? "admin" : screen}
        setScreen={setScreen}
        learner={learner}
        onSwitchRole={() => {
          const nextRole = role === "admin" ? "learner" : "admin";
          setRole(nextRole);
          setScreen(nextRole === "admin" ? "admin" : "dashboard");
        }}
        onLogout={handleLogout}
      />
      <div style={{ flex: 1, padding: "36px 42px", maxWidth: 980, overflowX: "hidden" }}>
        {content}
      </div>
    </div>
  );
}
