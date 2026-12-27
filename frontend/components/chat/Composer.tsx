"use client";

import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { SendHorizonal, Square } from "lucide-react";
import { Button } from "@/components/ui/Button";

interface Props {
  busy: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
}

export function Composer({ busy, onSend, onStop }: Props) {
  const [text, setText] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [text]);

  const submit = (e?: FormEvent) => {
    e?.preventDefault();
    const t = text.trim();
    if (!t || busy) return;
    onSend(t);
    setText("");
  };

  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <form onSubmit={submit} className="chat-composer border-t border-line bg-cream/90 p-3 backdrop-blur-xl sm:p-4">
      <div className="chat-composer-box mx-auto flex max-w-3xl items-end gap-2 rounded-[1.35rem] border border-line bg-white p-2 shadow-lift transition focus-within:border-chili focus-within:ring-2 focus-within:ring-chili/20 sm:p-2.5">
        <label htmlFor="composer" className="sr-only">
          Message the genie
        </label>
        <textarea
          id="composer"
          ref={ref}
          rows={1}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKey}
          placeholder="What are you craving?"
          className="chat-textarea max-h-40 min-h-[2.7rem] flex-1 resize-none bg-transparent px-2.5 py-2.5 text-sm leading-6 outline-none placeholder:text-ink-soft/60"
        />
        {busy ? (
          <Button variant="secondary" onClick={onStop} aria-label="Stop generating">
            <Square className="h-4 w-4" aria-hidden="true" />
            Stop
          </Button>
        ) : (
          <Button type="submit" disabled={!text.trim()} aria-label="Send message">
            <SendHorizonal className="h-4 w-4" aria-hidden="true" />
            <span className="hidden sm:inline">Send</span>
          </Button>
        )}
      </div>
      <p className="mx-auto mt-2 flex max-w-3xl flex-wrap items-center justify-between gap-x-3 gap-y-1 px-1 text-[10px] text-ink-soft sm:text-[11px]"><span>Enter to send · Shift+Enter for a new line</span><span>Orders are placed only after you confirm.</span></p>
    </form>
  );
}
