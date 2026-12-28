"use client";

import { useState } from "react";
import { Bot, X } from "lucide-react";

const answers: Record<string, string> = {
  process: "THEERVU helps you describe a problem, organise supporting evidence, review important facts and prepare possible next steps. You remain in control of every decision.",
  refund: "For a refund issue, keep your order details, payment confirmation, seller communication and any refund request response. THEERVU can help organise these details.",
  account: "You can explore the public website without an account. Account access is intended for saving and returning to your cases when those features are enabled.",
};

export function AssistantLauncher() {
  const [open, setOpen] = useState(false);
  const [answer, setAnswer] = useState("");

  return <>
    {open && <section className="chat-panel" aria-label="THEERVU assistant">
      <div className="chat-head"><div><strong>THEERVU Assistant</strong><div style={{fontSize:11,opacity:.8}}>Tamil & English guidance</div></div>
        <button type="button" onClick={() => setOpen(false)} aria-label="Close assistant" style={{background:"transparent",border:0,color:"white"}}><X size={19}/></button>
      </div>
      <div className="chat-body">
        <div className="chat-message">Hello! I can explain how THEERVU works and help you find the right section.</div>
        {answer && <div className="chat-message" aria-live="polite">{answer}</div>}
        <div className="chat-options">
          <button type="button" onClick={() => setAnswer(answers.process)}>How does THEERVU work?</button>
          <button type="button" onClick={() => setAnswer(answers.refund)}>I have a refund problem</button>
          <button type="button" onClick={() => setAnswer(answers.account)}>Do I need an account?</button>
        </div>
      </div>
      <div className="chat-disclaimer">This initial assistant provides general product guidance only. It does not determine legal rights or replace verified case-specific guidance.</div>
    </section>}
    <button className="chat-launcher" type="button" onClick={() => setOpen((value) => !value)} aria-label={open ? "Close THEERVU assistant" : "Open THEERVU assistant"} aria-expanded={open}>
      {open ? <X size={24}/> : <Bot size={26}/>}
    </button>
  </>;
}