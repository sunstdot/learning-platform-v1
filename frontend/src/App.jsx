import { BrowserRouter, Routes, Route } from "react-router-dom";
import { App as AntApp, ConfigProvider } from "antd";
import zhCN from "antd/locale/zh_CN";
import LearningPage from "./pages/LearningPage";
import KnowledgeMapPage from "./pages/KnowledgeMapPage";
import "./App.css";

const antTheme = {
  token: {
    colorPrimary: "#0f766e",
    colorInfo: "#0f766e",
    colorSuccess: "#15803d",
    colorWarning: "#b45309",
    colorError: "#be123c",
    colorTextBase: "#141817",
    colorBgContainer: "#ffffff",
    colorBorder: "#e3e6e4",
    colorBorderSecondary: "#edf0ee",
    borderRadius: 8,
    borderRadiusLG: 12,
    borderRadiusSM: 6,
    fontFamily: "'Inter', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', system-ui, sans-serif",
    fontSize: 13.5,
  },
  components: {
    Button: {
      controlHeight: 34,
      controlHeightSM: 26,
      controlHeightLG: 42,
      fontWeight: 500,
    },
    Input: {
      controlHeight: 34,
      controlHeightSM: 28,
    },
    Select: {
      controlHeight: 34,
      controlHeightSM: 28,
    },
    Modal: {
      borderRadiusLG: 14,
    },
  },
};

function App() {
  return (
    <ConfigProvider locale={zhCN} theme={antTheme}>
      <AntApp>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LearningPage />} />
            <Route path="/knowledge-map/:bookId" element={<KnowledgeMapPage />} />
          </Routes>
        </BrowserRouter>
      </AntApp>
    </ConfigProvider>
  );
}

export default App;
