"use client";

import { SignUp } from "@clerk/nextjs";

export default function SignupPage() {
  return (
    <main className="flex flex-col items-center justify-center p-8 py-16">
      <div className="max-w-md w-full space-y-8 text-center">
        <div className="space-y-2">
          <h1 className="text-4xl font-bold text-primary">Agenclaw</h1>
          <p className="text-text-muted text-lg">Create your account</p>
        </div>

        <div className="flex justify-center">
          <SignUp
            appearance={{
              elements: {
                rootBox: "mx-auto",
                card: "bg-white shadow-lg rounded-xl",
                formButtonPrimary: "bg-primary hover:bg-primary-dark",
                footerActionLink: "text-primary hover:text-primary-dark",
              },
            }}
            routing="path"
            path="/signup"
            signInUrl="/login"
            forceRedirectUrl="/dashboard"
          />
        </div>
      </div>
    </main>
  );
}
