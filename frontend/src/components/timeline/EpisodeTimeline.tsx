import React, { useEffect, useState } from 'react';
import { Episode } from '@/types';
import { EpisodeCard } from './EpisodeCard';

// Mock data for initial development
const MOCK_EPISODES: Episode[] = [
  {
    episode_id: "550e8400-e29b-41d4-a716-446655440000",
    timestamp: new Date().toISOString(),
    source_type: "meeting",
    actors: ["user_alice", "user_bob"],
    context: {
      raw_text: "Alice agreed to lead the frontend migration project starting next week.",
      metadata: { duration: 30 }
    },
    confidence: 0.98
  },
  {
    episode_id: "550e8400-e29b-41d4-a716-446655440001",
    timestamp: new Date(Date.now() - 3600000).toISOString(),
    source_type: "decision",
    actors: ["system_mews"],
    context: {
      raw_text: "System promoted 'Frontend Migration' to a high-priority Topic entity.",
      metadata: { reason: "high_frequency_mention" }
    },
    confidence: 0.85
  }
];

export const EpisodeTimeline: React.FC = () => {
  const [episodes, setEpisodes] = useState<Episode[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // In Week 1, we will try to fetch, if fail, use mock.
    const fetchEpisodes = async () => {
      try {
        const res = await fetch('http://localhost:8000/debug/episodes');
        if (res.ok) {
          const data = await res.json();
          setEpisodes(data.length > 0 ? data : MOCK_EPISODES);
        } else {
          setEpisodes(MOCK_EPISODES);
        }
      } catch (e) {
        console.warn("API not reachable, using mock data", e);
        setEpisodes(MOCK_EPISODES);
      } finally {
        setLoading(false);
      }
    };

    fetchEpisodes();
  }, []);

  if (loading) return <div className="p-8 text-center text-muted-foreground">Loading Memory Substrate...</div>;

  return (
    <div className="max-w-3xl mx-auto p-6">
      <div className="mb-8 border-b border-border pb-4">
        <h2 className="text-2xl font-bold">Episode Timeline</h2>
        <p className="text-muted-foreground">Chronological stream of experience.</p>
      </div>
      
      <div className="space-y-6 relative before:absolute before:inset-0 before:ml-5 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-border before:to-transparent">
        {episodes.map(ep => (
          <div key={ep.episode_id}>
              <EpisodeCard episode={ep} />
          </div>
        ))}
        {episodes.length === 0 && (
          <div className="text-center p-12 border border-dashed border-border rounded-lg">
            No memories recorded yet.
          </div>
        )}
      </div>
    </div>
  );
};
