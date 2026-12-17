import { Route, Routes } from 'react-router-dom';
import ProtectedRoute from './components/PublicOrProtected';
import Calm from './pages/Calm';
import Challenge from './pages/Challenge';
import Family from './pages/Family';
import Games from './pages/Games';
import Goals from './pages/Goals';
import Home from './pages/Home';
import Journal from './pages/Journal';
import JournalNew from './pages/JournalNew';
import Lift from './pages/Lift';
import Login from './pages/Login';
import Progress from './pages/Progress';
import Quiz from './pages/Quiz';
import Reframe from './pages/Reframe';
import Register from './pages/Register';
import Roleplay from './pages/Roleplay';
import RoleplayChat from './pages/RoleplayChat';
import Safety from './pages/Safety';
import Settings from './pages/Settings';
import Welcome from './pages/Welcome';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Welcome />} />
      <Route path="/register" element={<Register />} />
      <Route path="/login" element={<Login />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/quiz" element={<Quiz />} />
        <Route path="/goals" element={<Goals />} />
        <Route path="/home" element={<Home />} />
        <Route path="/challenge" element={<Challenge />} />
        <Route path="/journal" element={<Journal />} />
        <Route path="/journal/new" element={<JournalNew />} />
        <Route path="/roleplay" element={<Roleplay />} />
        <Route path="/roleplay/chat/:sessionId" element={<RoleplayChat />} />
        <Route path="/reframe" element={<Reframe />} />
        <Route path="/calm" element={<Calm />} />
        <Route path="/family" element={<Family />} />
        <Route path="/lift" element={<Lift />} />
        <Route path="/games" element={<Games />} />
        <Route path="/progress" element={<Progress />} />
        <Route path="/safety" element={<Safety />} />
        <Route path="/settings" element={<Settings />} />
      </Route>
    </Routes>
  );
}
