import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "./layouts/AppLayout";
import Landing from "./pages/Landing";
import Dashboard from "./pages/Dashboard";
import Careers from "./pages/Careers";
import SkillGap from "./pages/SkillGap";
import Roadmap from "./pages/Roadmap";
import Login from "./pages/Login";
import Resume from "./pages/Resume";
import KnowledgeGraph from "./pages/KnowledgeGraph";
import Assessments from "./pages/Assessments";
import Progress from "./pages/Progress";
import Evaluation from "./pages/Evaluation";
import MySkills from "./pages/MySkills";
import Profile from "./pages/Profile";
import RequireAuth from "./components/RequireAuth";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/careers" element={<Careers />} />
          <Route path="/skill-gap" element={<SkillGap />} />
          <Route path="/roadmap" element={<Roadmap />} />
          <Route path="/resume" element={<Resume />} />
          <Route path="/graph" element={<KnowledgeGraph />} />
          <Route path="/assessments" element={<Assessments />} />
          <Route path="/progress" element={<Progress />} />
          <Route path="/evaluation" element={<Evaluation />} />
          <Route path="/skills" element={<MySkills />} />
          <Route path="/profile" element={<Profile />} />
        </Route>
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
