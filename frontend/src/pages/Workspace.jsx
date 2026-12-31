import { useEffect } from "react";

import ChatPanel from "../components/ChatPanel";
import DocumentPanel from "../components/DocumentPanel";
import MotionButton from "../components/MotionButton";
import { useChat } from "../hooks/useChat";
import { useDocuments } from "../hooks/useDocuments";
import { Spot } from "../scene";

export default function Workspace({ username, onLogOut, motion, toggleMotion }) {
  const library = useDocuments();
  const chat = useChat();

  // On a phone the login form is far down the page. Start this page at the top.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, []);

  // The sheets that the latest answer came from get the highlighter.
  const cited = new Set(chat.messages.at(-1)?.sources?.map((source) => source.document));
  const names = new Set(library.documents);
  if (library.processing) names.add(library.processing);
  const sheets = [...names].map((name) => ({
    name,
    marked: cited.has(name),
    cutting: name === library.processing,
  }));

  return (
    <div className="workspace">
      <header>
        <strong>Ask My Docs</strong>
        <MotionButton motion={motion} toggleMotion={toggleMotion} />
        <span className="username">{username}</span>
        <button className="link" onClick={onLogOut}>Log out</button>
      </header>

      <aside>
        <Spot sheets={sheets} searching={chat.loading}>
          {sheets.length === 0 && <p>Your desk is empty. Add a document to start.</p>}
        </Spot>
        <DocumentPanel {...library} />
      </aside>

      <ChatPanel {...chat} />
    </div>
  );
}
