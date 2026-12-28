import { WorkspaceStepPage } from "@/components/pages/workspace-step-page";
export default function Page() { return <WorkspaceStepPage title={"Review extracted facts"} description={"Check every extracted detail and correct it. Extracted information must not be treated as confirmed until you approve it."} nextHref={"/app/problem/summary"}/>; }
