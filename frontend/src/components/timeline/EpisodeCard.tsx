import React, { useState } from 'react';
import { Episode } from '@/types';
import { format } from 'date-fns';
import { ChevronDown, ChevronUp, MessageSquare, Briefcase, Zap, GitCommit } from 'lucide-react';
import { clsx } from 'clsx';

interface EpisodeCardProps {
  episode: Episode;
}

const SourceIcon = ({ type }: { type: string }) => {
  switch (type) {
    case 'chat': return <MessageSquare className="w-4 h-4" />;
    case 'meeting': return <Briefcase className="w-4 h-4" />;
    case 'tool': return <Zap className="w-4 h-4" />;
    case 'decision': return <GitCommit className="w-4 h-4" />;
    default: return <MessageSquare className="w-4 h-4" />;
  }
};

export const EpisodeCard: React.FC<EpisodeCardProps> = ({ episode }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="bg-card text-card-foreground border border-border rounded-lg shadow-sm hover:shadow-md transition-all mb-4 overflow-hidden">
      {/* Header */}
      <div 
        className="p-4 flex items-center justify-between cursor-pointer bg-muted/30"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center space-x-3">
          <div className={clsx(
            "p-2 rounded-full",
            episode.source_type === 'decision' ? "bg-accent text-accent-foreground" : "bg-muted text-muted-foreground"
          )}>
            <SourceIcon type={episode.source_type} />
          </div>
          <div>
            <div className="text-sm font-mono text-muted-foreground">
              {format(new Date(episode.timestamp), 'MMM dd, HH:mm:ss')}
            </div>
            <div className="text-sm font-semibold capitalize">
              {episode.source_type} Episode
            </div>
          </div>
        </div>
        
        <div className="flex items-center space-x-4">
           {/* Confidence Indicator */}
           <div className="text-xs text-muted-foreground flex flex-col items-end">
             <span>Confidence</span>
             <div className="w-16 h-1 bg-muted rounded-full overflow-hidden mt-1">
               <div 
                 className="h-full bg-blue-500" 
                 style={{ width: `${episode.confidence * 100}%` }}
               />
             </div>
           </div>
           
           {expanded ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
        </div>
      </div>

      {/* Preview Content (Always Visible if not distinct from expanded) */}
      {!expanded && (
        <div className="p-4 pt-0 text-sm text-foreground/80 line-clamp-2">
           {episode.context.raw_text}
        </div>
      )}

      {/* Expanded Content */}
      {expanded && (
        <div className="p-4 border-t border-border bg-background">
          <div className="grid grid-cols-2 gap-4">
            
            {/* Left: Metadata & Structure */}
            <div className="space-y-4">
               <div>
                 <h4 className="text-xs uppercase tracking-wider text-muted-foreground mb-2">Actors</h4>
                 <div className="flex flex-wrap gap-2">
                   {episode.actors.map(actor => (
                     <span key={actor} className="px-2 py-1 bg-accent/50 rounded text-xs font-mono border border-accent">
                       {actor}
                     </span>
                   ))}
                   {episode.actors.length === 0 && <span className="text-xs text-muted-foreground italic">No actors detected</span>}
                 </div>
               </div>

               <div>
                 <h4 className="text-xs uppercase tracking-wider text-muted-foreground mb-2">Structure ID</h4>
                 <code className="text-xs bg-muted px-2 py-1 rounded select-all">
                   {episode.episode_id}
                 </code>
               </div>
            </div>

            {/* Right: Raw Context */}
            <div>
              <h4 className="text-xs uppercase tracking-wider text-muted-foreground mb-2">Raw Experience Context</h4>
              <div className="bg-muted/20 p-3 rounded-md border border-border text-sm font-mono whitespace-pre-wrap">
                {episode.context.raw_text}
              </div>
              
              {Object.keys(episode.context.metadata).length > 0 && (
                <div className="mt-4">
                    <h4 className="text-xs uppercase tracking-wider text-muted-foreground mb-2">Metadata</h4>
                    <pre className="text-xs bg-muted/20 p-2 rounded overflow-auto">
                      {JSON.stringify(episode.context.metadata, null, 2)}
                    </pre>
                </div>
              )}
            </div>

          </div>
        </div>
      )}
    </div>
  );
};
