"use client";

import { useEffect, useState } from "react";
import { apiFetch, API_BASE_URL } from "@/lib/api";

type IntegrationStatus = {
  publishing_platform: string;
  scheduler: string;
  buffer_client_available: boolean;
  buffer_api_key_present: boolean;
  buffer_organization_id_present: boolean;
  facebook_channel_id_present: boolean;
  draft_credentials_present: boolean;
  live_connection_verified: boolean;
  scheduled_publishing_enabled: boolean;
  publishing_enabled: boolean;
  drive_archive_verification_available: boolean;
  approval_required: boolean;
};

export default function PublishPage() {
  const [status, setStatus] = useState<IntegrationStatus | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch(`${API_BASE_URL}/api/social/status`)
      .then(async (response) => {
        if (!response.ok) throw new Error("Could not read publishing integration status.");
        return response.json();
      })
      .then(setStatus)
      .catch((reason: unknown) => {
        setError(reason instanceof Error ? reason.message : "Status unavailable.");
      });
  }, []);

  return (
    <main className="mx-auto flex min-h-[60vh] max-w-4xl flex-col gap-6 px-6 py-10">
      <header className="space-y-2">
        <p className="text-xs font-semibold uppercase tracking-widest text-emerald-400">
          Facebook only · Buffer only
        </p>
        <h1 className="text-3xl font-bold text-white">Wildlife publishing approval</h1>
        <p className="max-w-2xl text-sm text-zinc-400">
          Approved African wildlife content will be scheduled to the Nature Frontiers SA
          Facebook Page through Buffer. This screen does not publish or schedule posts.
        </p>
      </header>

      <section className="rounded-xl border border-white/10 bg-white/[0.03] p-5">
        <h2 className="text-sm font-semibold text-white">Integration readiness</h2>
        {error ? <p className="mt-3 text-sm text-amber-300">{error}</p> : null}
        {!status && !error ? <p className="mt-3 text-sm text-zinc-400">Checking configuration…</p> : null}
        {status ? (
          <dl className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <dt className="text-xs text-zinc-500">Publishing destination</dt>
              <dd className="mt-1 text-sm font-medium text-white">Facebook</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Scheduler</dt>
              <dd className="mt-1 text-sm font-medium text-white">Buffer</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Buffer API key present on this server</dt>
              <dd className="mt-1 text-sm text-white">{status.buffer_api_key_present ? "Yes" : "No"}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Buffer organization ID present</dt>
              <dd className="mt-1 text-sm text-white">{status.buffer_organization_id_present ? "Yes" : "No"}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Facebook channel ID present on this server</dt>
              <dd className="mt-1 text-sm text-white">{status.facebook_channel_id_present ? "Yes" : "No"}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Buffer credentials present</dt>
              <dd className="mt-1 text-sm text-white">{status.draft_credentials_present ? "Yes" : "No"}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Live Buffer API connection verified</dt>
              <dd className="mt-1 text-sm text-white">{status.live_connection_verified ? "Yes" : "No"}</dd>
            </div>
          </dl>
        ) : null}
      </section>

      <section className="rounded-xl border border-amber-400/20 bg-amber-400/[0.04] p-5">
        <h2 className="text-sm font-semibold text-amber-200">Scheduling is deliberately disabled</h2>
        <p className="mt-2 text-sm leading-6 text-zinc-300">
          The repository now contains a Facebook-only Buffer API client and a guarded draft path.
          No live Buffer API credentials have been connected to this server. Draft creation can be attempted only after credentials are configured and live-verified; scheduling remains disabled until a
          Drive integration independently verifies the archived master. This screen does not
          publish or schedule posts. Human approval remains mandatory.
        </p>
      </section>

      <section className="space-y-2 text-sm text-zinc-400">
        <h2 className="font-semibold text-white">Required production cadence</h2>
        <p>3 vertical 15-second Reels daily.</p>
        <p>2 educational African wildlife image posts daily.</p>
        <p>1 eight-minute 16:9 documentary weekly.</p>
      </section>
    </main>
  );
}
