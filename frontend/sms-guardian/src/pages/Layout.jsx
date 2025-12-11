
import React from 'react';

export default function Layout({ children }) {
  return (
    <div className="min-h-screen bg-black text-white font-sans antialiased selection:bg-indigo-500 selection:text-white flex flex-col items-center justify-center py-12 px-4">
      {children}
    </div>
  );
}
