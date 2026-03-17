import { useState } from 'react'
import { EpisodeTimeline } from '@/components/timeline/EpisodeTimeline'

function App() {
  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      <header className="border-b border-border p-4 bg-background/50 backdrop-blur sticky top-0 z-10">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
           <div className="flex items-center space-x-2">
             <div className="w-3 h-3 bg-blue-500 rounded-full animate-pulse"></div>
             <h1 className="text-xl font-bold font-mono tracking-tight">MEWS <span className="text-muted-foreground font-normal">Observatory</span></h1>
           </div>
           <div className="text-xs font-mono text-muted-foreground">
             v0.1.0-alpha
           </div>
        </div>
      </header>

      <main className="flex-1 overflow-auto">
        <EpisodeTimeline />
      </main>
    </div>
  )
}

export default App
