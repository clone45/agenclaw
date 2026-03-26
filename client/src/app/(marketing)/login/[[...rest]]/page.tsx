"use client";

import { SignIn } from "@clerk/nextjs";

export default function LoginPage() {
  return (
    <main className="flex flex-col items-center justify-center p-8 py-16">
      <div className="max-w-md w-full space-y-8 text-center">
        <div className="space-y-2">
          <h1 className="text-4xl font-bold text-primary">Agenclaw</h1>
          <p className="text-text-muted text-lg">Sign in to your account</p>
        </div>

        <div className="flex justify-center">
          <SignIn
            appearance={{
              elements: {
                rootBox: "mx-auto",
                card: "bg-white shadow-lg rounded-xl",
                formButtonPrimary: "bg-primary hover:bg-primary-dark",
                footerActionLink: "text-primary hover:text-primary-dark",
              },
            }}
            routing="path"
            path="/login"
            signUpUrl="/signup"
            forceRedirectUrl="/dashboard"
          />
        </div>
      </div>
    </main>
  );
}
