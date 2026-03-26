"use client";

import { useUser, useAuth } from "@clerk/nextjs";
import { useState, useRef, useEffect } from "react";
import DashboardLayout from "@/components/DashboardLayout";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Message {
  role: "user" | "assistant";
  content: string;
}

export default function DashboardPage() {
  const { isLoaded } = useUser();
  const { userId } = useAuth();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [gatewayStatus, setGatewayStatus] = useState<string>("unknown");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    if (!userId) return;
    fetch(`${API_URL}/api/gateway/status`, {
      headers: { Authorization: `Bearer ${userId}` },
    })
      .then((r) => r.json())
      .then((data) => setGatewayStatus(data.status))
      .catch(() => setGatewayStatus("error"));
  }, [userId]);

  async function provisionGateway() {
    if (!userId) return;
    setGatewayStatus("provisioning");
    try {
      const res = await fetch(`${API_URL}/api/gateway/provision`, {
        method: "POST",
        headers: { Authorization: `Bearer ${userId}` },
      });
      const data = await res.json();
      setGatewayStatus(data.status === "provisioning" ? "running" : data.status);
    } catch {
      setGatewayStatus("error");
    }
  }

  async function sendMessage() {
    if (!input.trim() || !userId || isLoading) return;

    const userMessage = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMessage }]);
    setIsLoading(true);

    try {
      const res = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${userId}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ message: userMessage }),
      });

      if (!res.ok) {
        const error = await res.json();
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: `Error: ${error.detail || "Unknown error"}` },
        ]);
        return;
      }

      const reader = res.body?.getReader();
      if (!reader) return;

      const decoder = new TextDecoder();
      let assistantContent = "";

      setMessages((prev) => [...prev, { role: "assistant", content: "" }]);

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split("\n");

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6);
          if (data === "[DONE]") break;

          try {
            const parsed = JSON.parse(data);
            const delta = parsed.choices?.[0]?.delta?.content;
            if (delta) {
              assistantContent += delta;
              setMessages((prev) => {
                const updated = [...prev];
                updated[updated.length - 1] = {
                  role: "assistant",
                  content: assistantContent,
                };
                return updated;
              });
            }
          } catch {
            // Skip unparseable lines
          }
        }
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Error: Failed to connect to agent." },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  if (!isLoaded) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-text-muted">Loading...</p>
      </div>
    );
  }

  return (
    <DashboardLayout>
      <div className="flex-1 flex flex-col max-w-5xl mx-auto w-full px-6 py-6">
        {gatewayStatus !== "running" && (
          <div className="mb-6 rounded-xl border border-gray-200 bg-white p-6 text-center">
            <h2 className="text-xl font-semibold text-text">
              {gatewayStatus === "not_provisioned"
                ? "No agent running"
                : gatewayStatus === "provisioning"
                  ? "Starting your agent..."
                  : gatewayStatus === "error"
                    ? "Could not reach server"
                    : `Agent status: ${gatewayStatus}`}
            </h2>
            <p className="mt-1 text-sm text-text-muted">
              Launch an OpenClaw agent to start chatting.
            </p>
            {(gatewayStatus === "not_provisioned" ||
              gatewayStatus === "not_found" ||
              gatewayStatus === "exited") && (
              <button
                onClick={provisionGateway}
                className="mt-4 bg-primary text-white px-6 py-2 rounded-lg font-medium hover:bg-primary-dark transition-colors"
              >
                Launch Agent
              </button>
            )}
          </div>
        )}

        <div className="flex-1 overflow-y-auto space-y-4 mb-4">
          {messages.length === 0 && gatewayStatus === "running" && (
            <div className="text-center py-12 text-text-muted">
              <p className="text-lg">Your agent is ready.</p>
              <p className="text-sm mt-1">Send a message to get started.</p>
            </div>
          )}
          {messages.map((msg, i) => (
            <div
              key={i}
              className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[80%] rounded-xl px-4 py-3 ${
                  msg.role === "user"
                    ? "bg-primary text-white"
                    : "bg-white border border-gray-200 text-text"
                }`}
              >
                <p className="whitespace-pre-wrap text-sm">{msg.content}</p>
              </div>
            </div>
          ))}
          {isLoading && messages[messages.length - 1]?.role === "user" && (
            <div className="flex justify-start">
              <div className="bg-white border border-gray-200 rounded-xl px-4 py-3">
                <p className="text-sm text-text-muted animate-pulse">Thinking...</p>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="shrink-0 border-t border-gray-200 pt-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex gap-3"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                gatewayStatus === "running"
                  ? "Message your agent..."
                  : "Launch an agent first..."
              }
              disabled={gatewayStatus !== "running" || isLoading}
              className="flex-1 rounded-xl border border-gray-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed"
            />
            <button
              type="submit"
              disabled={gatewayStatus !== "running" || isLoading || !input.trim()}
              className="bg-primary text-white px-6 py-3 rounded-xl text-sm font-medium hover:bg-primary-dark transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Send
            </button>
          </form>
        </div>
      </div>
    </DashboardLayout>
  );
}
