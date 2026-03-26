"use client";

import { useAuth } from "@clerk/nextjs";
import { useState, useEffect } from "react";
import DashboardLayout from "@/components/DashboardLayout";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ChannelField {
  key: string;
  label: string;
  type: string;
  placeholder: string;
  required: boolean;
}

interface ChannelDefinition {
  id: string;
  label: string;
  description: string;
  fields: ChannelField[];
  docs_url: string;
}

interface ConfiguredChannel {
  enabled: boolean;
  configured: boolean;
}

export default function IntegrationsPage() {
  const { userId } = useAuth();
  const [channels, setChannels] = useState<ChannelDefinition[]>([]);
  const [configured, setConfigured] = useState<Record<string, ConfiguredChannel>>({});
  const [expandedChannel, setExpandedChannel] = useState<string | null>(null);
  const [fieldValues, setFieldValues] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    fetch(`${API_URL}/api/channels`)
      .then((r) => r.json())
      .then((data) => setChannels(data.channels))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!userId) return;
    fetch(`${API_URL}/api/channels/configured`, {
      headers: { Authorization: `Bearer ${userId}` },
    })
      .then((r) => r.json())
      .then((data) => setConfigured(data.channels))
      .catch(() => {});
  }, [userId]);

  function toggleExpand(channelId: string) {
    if (expandedChannel === channelId) {
      setExpandedChannel(null);
      setFieldValues({});
    } else {
      setExpandedChannel(channelId);
      setFieldValues({});
    }
    setMessage(null);
  }

  async function saveChannel(channelId: string) {
    if (!userId) return;
    setSaving(true);
    setMessage(null);

    try {
      const res = await fetch(`${API_URL}/api/channels/${channelId}`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${userId}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ fields: fieldValues }),
      });

      const data = await res.json();
      if (!res.ok) {
        setMessage({ type: "error", text: data.detail || "Failed to save" });
        return;
      }

      setMessage({ type: "success", text: data.message });
      setConfigured((prev) => ({
        ...prev,
        [channelId]: { enabled: true, configured: true },
      }));
      setExpandedChannel(null);
      setFieldValues({});
    } catch {
      setMessage({ type: "error", text: "Failed to connect to server" });
    } finally {
      setSaving(false);
    }
  }

  async function disableChannel(channelId: string) {
    if (!userId) return;
    setSaving(true);

    try {
      const res = await fetch(`${API_URL}/api/channels/${channelId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${userId}` },
      });

      if (res.ok) {
        setConfigured((prev) => ({
          ...prev,
          [channelId]: { enabled: false, configured: true },
        }));
        setMessage({ type: "success", text: `${channelId} disabled` });
      }
    } catch {
      setMessage({ type: "error", text: "Failed to disable channel" });
    } finally {
      setSaving(false);
    }
  }

  return (
    <DashboardLayout>
      <div className="max-w-3xl mx-auto w-full px-6 py-8">
        <h2 className="text-2xl font-bold text-text">Integrations</h2>
        <p className="mt-1 text-text-muted">
          Connect your OpenClaw agent to messaging platforms and services.
        </p>

        {message && (
          <div
            className={`mt-4 px-4 py-3 rounded-lg text-sm ${
              message.type === "success"
                ? "bg-green-50 text-green-800 border border-green-200"
                : "bg-red-50 text-red-800 border border-red-200"
            }`}
          >
            {message.text}
          </div>
        )}

        <div className="mt-8 space-y-4">
          {channels.map((channel) => {
            const config = configured[channel.id];
            const isEnabled = config?.enabled;
            const isExpanded = expandedChannel === channel.id;

            return (
              <div
                key={channel.id}
                className="rounded-xl border border-gray-200 bg-white overflow-hidden"
              >
                {/* Channel header */}
                <div className="flex items-center justify-between px-6 py-4">
                  <div className="flex-1">
                    <div className="flex items-center gap-3">
                      <h3 className="font-semibold text-text">{channel.label}</h3>
                      {isEnabled && (
                        <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full font-medium">
                          Connected
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-sm text-text-muted">
                      {channel.description}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 ml-4">
                    {isEnabled && (
                      <button
                        onClick={() => disableChannel(channel.id)}
                        disabled={saving}
                        className="text-sm text-red-600 hover:text-red-700 font-medium disabled:opacity-50"
                      >
                        Disable
                      </button>
                    )}
                    <button
                      onClick={() => toggleExpand(channel.id)}
                      className="text-sm bg-gray-100 hover:bg-gray-200 text-text px-4 py-2 rounded-lg font-medium transition-colors"
                    >
                      {isExpanded ? "Cancel" : isEnabled ? "Reconfigure" : "Configure"}
                    </button>
                  </div>
                </div>

                {/* Expanded config form */}
                {isExpanded && (
                  <div className="border-t border-gray-200 px-6 py-4 bg-gray-50">
                    <div className="space-y-4">
                      {channel.fields.map((field) => (
                        <div key={field.key}>
                          <label className="block text-sm font-medium text-text mb-1">
                            {field.label}
                            {field.required && (
                              <span className="text-red-500 ml-1">*</span>
                            )}
                          </label>
                          <input
                            type={field.type === "password" ? "password" : "text"}
                            placeholder={field.placeholder}
                            value={fieldValues[field.key] || ""}
                            onChange={(e) =>
                              setFieldValues((prev) => ({
                                ...prev,
                                [field.key]: e.target.value,
                              }))
                            }
                            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent"
                          />
                        </div>
                      ))}
                    </div>
                    <div className="mt-4 flex items-center gap-3">
                      <button
                        onClick={() => saveChannel(channel.id)}
                        disabled={saving}
                        className="bg-primary text-white px-5 py-2 rounded-lg text-sm font-medium hover:bg-primary-dark transition-colors disabled:opacity-50"
                      >
                        {saving ? "Saving..." : "Save & Connect"}
                      </button>
                      <a
                        href={channel.docs_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-sm text-primary hover:text-primary-dark font-medium"
                      >
                        Setup guide
                      </a>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </DashboardLayout>
  );
}
