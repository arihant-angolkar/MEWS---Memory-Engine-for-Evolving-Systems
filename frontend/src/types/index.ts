export type SourceType = 'meeting' | 'chat' | 'decision' | 'tool';

export interface EpisodeContext {
    raw_text: string;
    metadata: Record<string, any>;
}

export interface Episode {
    episode_id: string;
    timestamp: string;
    source_type: SourceType;
    actors: string[];
    context: EpisodeContext;
    confidence: number;
}
