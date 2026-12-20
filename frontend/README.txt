FormReady AI — Next.js frontend update
======================================

This archive contains app/page.tsx and app/layout.tsx, for the Next.js app
already created inside D:\FormReady-AI\frontend.

1. Back up the existing app/page.tsx and app/layout.tsx if you changed them.
2. Extract this archive into D:\FormReady-AI\frontend.
   Replace the two default files in app when asked. Keep globals.css and
   the installed Next.js dependencies.
3. In frontend\.env.local, set:
   NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
   Do NOT put private model API keys in the frontend.
4. Ensure the three shadcn components and icons are installed:
   npx.cmd shadcn@latest add button input textarea
   npm.cmd install lucide-react
5. Keep the local FastAPI backend running on port 8000 and the Kaggle
   model service / ngrok tunnel running.
6. From the frontend directory:
   npm.cmd run dev
   Open http://localhost:3000.
7. Click Load demo application, confirm the fictional-document checkbox,
   then Analyze application. The report should show 66.67% completion and
   a name difference for the sample case. Export JSON downloads the result.

The archive does not replace globals.css, package.json, or backend files.
It is a local prototype: use fictional data only. Search results come from
the current synthetic knowledge base. The benchmark table reports the
30-sample synthetic validation experiment shared in this conversation.

Run npm.cmd run build in your project to perform a build/type-check before
publishing. The local Windows project and live Kaggle service were not
available to the author of this frontend archive for execution testing.
