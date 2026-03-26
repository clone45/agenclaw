import Link from "next/link";

export default function HomePage() {
  return (
    <main className="flex-1">
      <section className="max-w-4xl mx-auto px-6 py-24 text-center">
        <h1 className="text-5xl font-bold tracking-tight text-text sm:text-6xl">
          Launch{" "}
          <span className="text-primary">OpenClaw Agents</span>
          <br />
          in seconds
        </h1>
        <p className="mt-6 text-lg text-text-muted max-w-2xl mx-auto">
          Agenclaw gives you a simple way to configure and launch OpenClaw
          agents right from your browser. No setup required.
        </p>
        <div className="mt-10 flex items-center justify-center gap-4">
          <Link
            href="/signup"
            className="bg-primary text-white px-8 py-3 rounded-lg text-lg font-medium hover:bg-primary-dark transition-colors"
          >
            Get Started
          </Link>
          <Link
            href="/login"
            className="border border-gray-300 text-text px-8 py-3 rounded-lg text-lg font-medium hover:bg-gray-50 transition-colors"
          >
            Sign In
          </Link>
        </div>
      </section>
    </main>
  );
}
