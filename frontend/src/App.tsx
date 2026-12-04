import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import CssBaseline from "@mui/material/CssBaseline";
import { ThemeProvider } from "@mui/material/styles";
import { Authenticated, Refine } from "@refinedev/core";
import { RefineThemes, ThemedLayout } from "@refinedev/mui";
import routerProvider from "@refinedev/react-router";
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router";

import { authProvider } from "./authProvider";
import { dataProvider } from "./dataProvider";
import { Health } from "./pages/Health";
import { Login } from "./pages/Login";
import { Register } from "./pages/Register";
import { MedioCreate } from "./pages/medios/MedioCreate";
import { MedioEdit } from "./pages/medios/MedioEdit";
import { MedioList } from "./pages/medios/MedioList";
import { MedioShow } from "./pages/medios/MedioShow";

function FullPageLoader() {
  return (
    <Box sx={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center" }}>
      <CircularProgress />
    </Box>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <ThemeProvider theme={RefineThemes.Blue}>
        <CssBaseline />
        <Refine
          authProvider={authProvider}
          dataProvider={dataProvider}
          routerProvider={routerProvider}
          resources={[
            {
              name: "prensa/medios",
              list: "/prensa/medios",
              create: "/prensa/medios/create",
              edit: "/prensa/medios/edit/:id",
              show: "/prensa/medios/show/:id",
              meta: { label: "Medios" },
            },
            { name: "health", list: "/health", meta: { label: "Estado" } },
          ]}
          options={{ syncWithLocation: true, warnWhenUnsavedChanges: true }}
        >
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route
              element={
                <Authenticated
                  key="protected"
                  fallback={<Navigate to="/login" replace />}
                  loading={<FullPageLoader />}
                >
                  <ThemedLayout>
                    <Outlet />
                  </ThemedLayout>
                </Authenticated>
              }
            >
              <Route path="/prensa/medios" element={<MedioList />} />
              <Route path="/prensa/medios/create" element={<MedioCreate />} />
              <Route path="/prensa/medios/edit/:id" element={<MedioEdit />} />
              <Route path="/prensa/medios/show/:id" element={<MedioShow />} />
              <Route path="/health" element={<Health />} />
              <Route path="*" element={<Navigate to="/prensa/medios" replace />} />
            </Route>
          </Routes>
        </Refine>
      </ThemeProvider>
    </BrowserRouter>
  );
}
