import CssBaseline from "@mui/material/CssBaseline";
import { ThemeProvider } from "@mui/material/styles";
import { Refine } from "@refinedev/core";
import { RefineThemes, ThemedLayout } from "@refinedev/mui";
import routerProvider from "@refinedev/react-router";
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router";

import { dataProvider } from "./dataProvider";
import { Health } from "./pages/Health";

export function App() {
  return (
    <BrowserRouter>
      <ThemeProvider theme={RefineThemes.Blue}>
        <CssBaseline />
        <Refine
          dataProvider={dataProvider}
          routerProvider={routerProvider}
          resources={[{ name: "health", list: "/health" }]}
          options={{ syncWithLocation: true, warnWhenUnsavedChanges: true }}
        >
          <Routes>
            <Route
              element={
                <ThemedLayout>
                  <Outlet />
                </ThemedLayout>
              }
            >
              <Route path="/health" element={<Health />} />
              <Route path="*" element={<Navigate to="/health" replace />} />
            </Route>
          </Routes>
        </Refine>
      </ThemeProvider>
    </BrowserRouter>
  );
}
