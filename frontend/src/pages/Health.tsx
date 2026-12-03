import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";

import { apiClient } from "../lib/api";

interface HealthPayload {
  status: string;
  db: string;
  version: string;
}

function describeError(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }
  return "Error desconocido al consultar el health check";
}

export function Health() {
  const [payload, setPayload] = useState<HealthPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    let cancelled = false;

    apiClient
      .get<HealthPayload>("/health/")
      .then((response) => {
        if (!cancelled) {
          setPayload(response.data);
        }
      })
      .catch((requestError: unknown) => {
        if (!cancelled) {
          setError(describeError(requestError));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <Box sx={{ maxWidth: 640 }}>
      <Typography variant="h4" component="h1" gutterBottom>
        Estado del sistema
      </Typography>
      <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
        Resultado del health check de la API de SIGOT.
      </Typography>

      <Paper variant="outlined" sx={{ p: 3 }}>
        {loading && (
          <Stack direction="row" spacing={2} alignItems="center">
            <CircularProgress size={24} />
            <Typography>Consultando /api/v1/health/…</Typography>
          </Stack>
        )}

        {!loading && error && (
          <Alert severity="error" data-testid="health-error">
            {error}
          </Alert>
        )}

        {!loading && payload && (
          <Stack spacing={1.5} data-testid="health-payload">
            <Typography>
              <strong>status:</strong> {payload.status}
            </Typography>
            <Typography>
              <strong>db:</strong> {payload.db}
            </Typography>
            <Typography>
              <strong>version:</strong> {payload.version}
            </Typography>
          </Stack>
        )}
      </Paper>
    </Box>
  );
}
