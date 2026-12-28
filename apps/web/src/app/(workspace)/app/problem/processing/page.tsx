import { WorkspaceStepPage } from "@/components/pages/workspace-step-page";
export default function Page() { return <WorkspaceStepPage title={"Processing status"} description={"The status of document processing and extraction will be displayed here when the worker integration is ready."} nextHref={"/app/problem/review-facts"}/>; }
