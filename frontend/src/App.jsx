import { BrowserRouter, Routes, Route } from "react-router-dom";
import { App as AntApp, ConfigProvider } from "antd";
import zhCN from "antd/locale/zh_CN";
import LearningPage from "./pages/LearningPage";
import KnowledgeMapPage from "./pages/KnowledgeMapPage";
import LadderPage from "./pages/LadderPage";
import "./App.css";

function App() {
  return (
    <ConfigProvider locale={zhCN}>
      <AntApp>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LearningPage />} />
            <Route path="/knowledge-map/:bookId" element={<KnowledgeMapPage />} />
            <Route path="/ladder" element={<LadderPage />} />
            <Route path="/ladder/:partId" element={<LadderPage />} />
          </Routes>
        </BrowserRouter>
      </AntApp>
    </ConfigProvider>
  );
}

export default App;
