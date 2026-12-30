import { Navigate, Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import Login from "./pages/Login";
import NewRequest from "./pages/NewRequest";
import RequestDetail from "./pages/RequestDetail";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<Home />} />
      <Route path="/new" element={<NewRequest />} />
      <Route path="/requests/:id" element={<RequestDetail />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
