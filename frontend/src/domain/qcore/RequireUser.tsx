import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

// Garde côté interface, calqué sur AdminRoute.tsx (qcore 7.1). UX seulement :
// la protection réelle est get_current_user sur chaque route /api/qcore.
export default function RequireUser() {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return null;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return <Outlet />;
}
