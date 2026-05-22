"use client";

import { useEffect, useState } from "react";

import { LearnerProfilePage } from "@/src/components/profile/LearnerProfilePage";
import { getRunSnapshot, getStudentProfile } from "@/src/lib/api";
import type { RunSnapshot, StudentProfileSnapshot } from "@/src/lib/types";

interface RunProfilePageProps {
  params: Promise<{
    runId: string;
  }>;
}

export default function RunProfileRoute({ params }: RunProfilePageProps) {
  const [runId, setRunId] = useState<string>("");
  const [snapshot, setSnapshot] = useState<RunSnapshot | null>(null);
  const [studentProfile, setStudentProfile] = useState<StudentProfileSnapshot | null>(null);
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
    <LearnerProfilePage
      learnerProfile={snapshot?.learner_profile ?? null}
      history={studentProfile?.profile_history ?? []}
      runId={runId}
    />
  );
}
