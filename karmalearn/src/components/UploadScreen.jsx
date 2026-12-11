import React, { useState, useRef } from "react";
import { Upload, FileUp, Sparkles, FileText, CheckCircle2, AlertCircle } from "lucide-react";
import { documentApi } from "../api/documentApi";
import {
  COLORS, FONT_HEAD, FONT_BODY, ScreenHeader, PrimaryButton, GhostButton,
  AILoadingLine, ErrorAlert,
} from "./common";

const SUPPORTED_EXTENSIONS = [".pdf", ".pptx", ".ppt", ".docx", ".doc"];

export default function UploadScreen({ learnerId = "LEARNER-ARUN-001", setScreen, onDocumentAnalyzed, onUploadReset }) {
  const [file, setFile] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const fileInputRef = useRef(null);

  const validateAndSelectFile = (selectedFile) => {
    setError(null);
    if (!selectedFile) return;

    const ext = "." + selectedFile.name.split(".").pop().toLowerCase();
    if (!SUPPORTED_EXTENSIONS.includes(ext)) {
      setError(`Unsupported file type '${ext}'. Please upload PDF, PPTX, or DOCX.`);
      return;
    }
    if (selectedFile.size === 0) {
      setError("Selected file is empty.");
      return;
    }

    setFile(selectedFile);
    processUpload(selectedFile);
  };

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (selected) {
      validateAndSelectFile(selected);
    }
  };

  const processUpload = async (fileToUpload) => {
    setAnalyzing(true);
    setError(null);
    setAnalysisResult(null);
    if (onUploadReset) {
      onUploadReset();
    }
    try {
      const res = await documentApi.analyzeDocument(fileToUpload, learnerId);
      setAnalysisResult(res);
      if (onDocumentAnalyzed) {
        onDocumentAnalyzed(res);
      }
    } catch (err) {
      setError(err.message || "Unable to process this document.");
    } finally {
      setAnalyzing(false);
    }
  };

  // One-click demo document handler
  const handleUseDemoDocument = async () => {
    setError(null);
    setAnalyzing(true);
    setAnalysisResult(null);
    if (onUploadReset) {
      onUploadReset();
    }
    try {
      const resp = await fetch("/Introduction_to_Data_Visualization.pdf");
      if (!resp.ok) {
        throw new Error("Demo PDF not accessible on frontend server.");
      }
      const blob = await resp.blob();
      const demoFile = new File([blob], "Introduction_to_Data_Visualization.pdf", { type: "application/pdf" });
      setFile(demoFile);
      const res = await documentApi.analyzeDocument(demoFile, learnerId);
      setAnalysisResult(res);
      if (onDocumentAnalyzed) {
        onDocumentAnalyzed(res);
      }
    } catch (err) {
      setError(err.message || "Failed to analyze demo document.");
    } finally {
      setAnalyzing(false);
    }
  };

  const topics = analysisResult?.topics_detected || [];
  const mappings = analysisResult?.competency_mappings || [];

  return (
    <div>
      <ScreenHeader
        eyebrow="Step 5 of the loop"
        title="AI Quiz Generator"
        subtitle="Upload learning material and generate grounded MCQs automatically using FAISS semantic retrieval."
      />

      {error && <ErrorAlert message={error} />}

      {/* Hidden file input */}
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileChange}
        accept=".pdf,.pptx,.ppt,.docx,.doc"
        style={{ display: "none" }}
      />

      {/* Upload Zone */}
      {!file && !analysisResult && (
        <div style={{ display: "flex", flexDirection: "column", gap: 14, marginBottom: 22 }}>
          <div style={{ display: "flex", gap: 12 }}>
            {["Upload PDF", "Upload PPTX", "Upload DOCX"].map((label) => (
              <button
                key={label}
                onClick={() => fileInputRef.current?.click()}
                disabled={analyzing}
                style={{
                  flex: 1, border: `1.5px dashed ${COLORS.line}`, borderRadius: 10, background: "#fff",
                  padding: "28px 12px", display: "flex", flexDirection: "column", alignItems: "center", gap: 10,
                  cursor: "pointer", fontFamily: FONT_BODY, fontSize: 13, color: COLORS.muted,
                  transition: "border-color .2s ease",
                }}
              >
                <Upload size={22} color={COLORS.navy} />
                <span style={{ fontWeight: 600, color: COLORS.ink }}>{label}</span>
                <span style={{ fontSize: 11, color: COLORS.muted }}>Click to browse files</span>
              </button>
            ))}
          </div>

          {/* Quick Demo Action */}
          <div style={{
            background: "#ffffff", border: `1px solid ${COLORS.saffron}60`, borderRadius: 10,
            padding: "16px 20px", display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12,
          }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <FileText size={20} color={COLORS.saffron} />
              <div>
                <div style={{ fontFamily: FONT_BODY, fontSize: 13.5, fontWeight: 600, color: COLORS.ink }}>
                  Use Verified Sample Document
                </div>
                <div style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted }}>
                  Introduction_to_Data_Visualization.pdf · 5 pages · MoSPI Official Training Material
                </div>
              </div>
            </div>
            <PrimaryButton
              icon={Sparkles}
              onClick={handleUseDemoDocument}
              disabled={analyzing}
              style={{ background: COLORS.saffron, color: COLORS.navyDeep, fontSize: 13, padding: "8px 16px" }}
            >
              Analyze Demo Document
            </PrimaryButton>
          </div>
        </div>
      )}

      {/* Uploaded File Status */}
      {file && (
        <div style={{
          background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10,
          padding: 16, marginBottom: 20, display: "flex", alignItems: "center", gap: 12,
        }}>
          <FileUp size={20} color={COLORS.navy} />
          <div>
            <div style={{ fontFamily: FONT_BODY, fontSize: 14, fontWeight: 600, color: COLORS.ink }}>
              {file.name}
            </div>
            <div style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted }}>
              {analysisResult ? `Analyzed · Document ID: ${analysisResult.document_id}` : "Processing..."}
            </div>
          </div>
          {!analyzing && analysisResult && (
            <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 6, color: COLORS.teal, fontSize: 12, fontWeight: 600 }}>
              <CheckCircle2 size={16} />
              <span>Document indexed with FAISS</span>
            </div>
          )}
        </div>
      )}

      {analyzing && <AILoadingLine text="AI is reading the document, creating chunks, and extracting key topics..." />}

      {/* Topics and Metadata Display */}
      {analysisResult && !analyzing && (
        <>
          <div style={{
            display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12, marginBottom: 20,
          }}>
            <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 8, padding: "12px 16px" }}>
              <div style={{ fontSize: 11.5, color: COLORS.muted }}>Pages / Slides</div>
              <div style={{ fontFamily: FONT_HEAD, fontSize: 20, fontWeight: 600, color: COLORS.ink, marginTop: 2 }}>
                {analysisResult.page_or_slide_count ?? "—"}
              </div>
            </div>
            <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 8, padding: "12px 16px" }}>
              <div style={{ fontSize: 11.5, color: COLORS.muted }}>FAISS Chunks</div>
              <div style={{ fontFamily: FONT_HEAD, fontSize: 20, fontWeight: 600, color: COLORS.ink, marginTop: 2 }}>
                {analysisResult.total_chunks ?? "—"}
              </div>
            </div>
            <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 8, padding: "12px 16px" }}>
              <div style={{ fontSize: 11.5, color: COLORS.muted }}>Mapped Competency</div>
              <div style={{ fontFamily: FONT_HEAD, fontSize: 16, fontWeight: 600, color: mappings[0]?.competency ? COLORS.teal : COLORS.rose, marginTop: 4 }}>
                {mappings[0]?.competency || "Unmapped (No matching domain)"}
              </div>
            </div>
          </div>

          <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 20, marginBottom: 24 }}>
            <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 12 }}>
              AI detected {topics.length} key learning topics
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              {topics.map((t) => (
                <span
                  key={t}
                  style={{
                    fontFamily: FONT_BODY, fontSize: 12.5, background: COLORS.paper,
                    color: COLORS.ink, padding: "6px 14px", borderRadius: 99,
                    border: `1px solid ${COLORS.line}`, fontWeight: 500,
                  }}
                >
                  {t}
                </span>
              ))}
            </div>
          </div>

          {(!mappings.length || !topics.length) && (
            <ErrorAlert message="Document analysis did not map a recognized competency or topic. Quiz generation requires an analyzed competency mapping." />
          )}

          <div style={{ display: "flex", gap: 12 }}>
            <PrimaryButton
              icon={Sparkles}
              onClick={() => setScreen("quiz")}
              disabled={!mappings[0]?.competency || !topics[0]}
            >
              Generate Grounded Quiz
            </PrimaryButton>
            <GhostButton onClick={() => { setFile(null); setAnalysisResult(null); setError(null); if (onUploadReset) onUploadReset(); }}>
              Upload Another Document
            </GhostButton>
          </div>
        </>
      )}
    </div>
  );
}
