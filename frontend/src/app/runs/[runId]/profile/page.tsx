"use client";

import { useEffect, useState } from "react";

import { LearnerProfilePage } from "@/src/components/profile/LearnerProfilePage";
import { PracticeSetCard } from "@/src/components/cards/PracticeSetCard";
import {
  getRunAssessment,
  getRunSnapshot,
  getStudentProfile,
  submitPracticeAttempt,
  submitResourceFeedback,
} from "@/src/lib/api";
import type {
  AssessmentSummary,
  PracticeAttemptPayload,
  ResourceFeedbackPayload,
  RunSnapshot,
  StudentProfileSnapshot,
} from "@/src/lib/types";

interface RunProfilePageProps {
  params: Promise<{
    runId: string;
  }>;
}

export default function RunProfileRoute({ params }: RunProfilePageProps) {
  const [runId, setRunId] = useState<string>("");
  const [snapshot, setSnapshot] = useState<RunSnapshot | null>(null);
  const [studentProfile, setStudentProfile] = useState<StudentProfileSnapshot | null>(null);
  const [assessment, setAssessment] = useState<AssessmentSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");

  useEffect(() => {
    let isMounted = true;

    async function loadProfile() {
      try {
        const resolvedParams = await params;
        if (!isMounted) {
          return;
        }
        setRunId(resolvedParams.runId);
        const nextSnapshot = await getRunSnapshot(resolvedParams.runId);
        if (!isMounted) {
          return;
        }
        setSnapshot(nextSnapshot);
        try {
          const nextAssessment = await getRunAssessment(resolvedParams.runId);
          if (isMounted) {
            setAssessment(nextAssessment);
          }
        } catch {
          if (isMounted) {
            setAssessment(nextSnapshot.assessment_summary ?? null);
          }
        }
        if (nextSnapshot.student_id) {
          const nextStudentProfile = await getStudentProfile(nextSnapshot.student_id);
          if (!isMounted) {
            return;
          }
          setStudentProfile(nextStudentProfile);
        }
      } catch (error) {
        if (!isMounted) {
          return;
        }
        setErrorMessage(
          error instanceof Error
            ? error.message
            : "Failed to load the learner profile.",
        );
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    void loadProfile();

    return () => {
      isMounted = false;
    };
  }, [params]);

  async function handlePracticeAttempt(payload: PracticeAttemptPayload) {
    if (!runId) {
      return;
    }
    const nextAssessment = await submitPracticeAttempt(runId, payload);
    setAssessment(nextAssessment);
  }

  async function handleResourceFeedback(payload: ResourceFeedbackPayload) {
    if (!runId) {
      return;
    }
    const nextAssessment = await submitResourceFeedback(runId, payload);
    setAssessment(nextAssessment);
  }

  if (isLoading) {
    return (
      <main style={{ padding: "32px" }}>
        <p>Loading learner profile...</p>
      </main>
    );
  }

  if (errorMessage) {
    return (
      <main style={{ padding: "32px" }}>
        <p>{errorMessage}</p>
      </main>
    );
  }

  return (
    <>
      <LearnerProfilePage
        learnerProfile={snapshot?.learner_profile ?? null}
        history={studentProfile?.profile_history ?? []}
        assessment={assessment}
        onSubmitFeedback={handleResourceFeedback}
        runId={runId}
      />
      {(snapshot?.cards_by_stage?.[snapshot.current_stage] ?? [])
        .filter((card) => card.card_type === "practice_set")
        .map((card) => (
          <PracticeSetCard key={card.card_id} card={card} onSubmitAttempt={handlePracticeAttempt} />
        ))}
    </>
  );
}
