import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './components/AppLayout'
import { AuthProvider } from './context/AuthContext'
import { ThemeProvider } from './context/ThemeContext'
import { WorkspaceProvider } from './context/WorkspaceContext'
import { CodingPage } from './pages/CodingPage'
import { AuthCallbackPage } from './pages/AuthCallbackPage'
import { InterviewPage } from './pages/InterviewPage'
import { LandingPage } from './pages/LandingPage'
import { LeaderboardPage } from './pages/LeaderboardPage'
import { LessonsPage } from './pages/LessonsPage'
import { NotesPage } from './pages/NotesPage'
import { PrivacyPage } from './pages/PrivacyPage'
import { ResumeCoachPage } from './pages/ResumeCoachPage'
import { SettingsPage } from './pages/SettingsPage'
import { SignInPage } from './pages/SignInPage'
import { SignUpPage } from './pages/SignUpPage'

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/privacy" element={<PrivacyPage />} />
            <Route path="/signin" element={<SignInPage />} />
            <Route path="/signup" element={<SignUpPage />} />
            <Route path="/auth/callback" element={<AuthCallbackPage />} />
            <Route
              path="/app"
              element={
                <WorkspaceProvider>
                  <AppLayout />
                </WorkspaceProvider>
              }
            >
              <Route index element={<Navigate to="lessons" replace />} />
              <Route path="lessons" element={<LessonsPage />} />
              <Route path="resume" element={<ResumeCoachPage />} />
              <Route path="coding" element={<CodingPage />} />
              <Route path="interview" element={<InterviewPage />} />
              <Route path="notes" element={<NotesPage />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route path="leaderboard" element={<LeaderboardPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  )
}
