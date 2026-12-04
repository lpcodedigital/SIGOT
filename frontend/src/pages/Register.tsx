import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useRegister } from "@refinedev/core";
import { useState, type FormEvent } from "react";
import { useSearchParams } from "react-router";

import type { RegisterVariables } from "../authProvider";

function messageFrom(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }
  return "No se pudo completar el registro.";
}

export function Register() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [password, setPassword] = useState<string>("");
  const [confirmation, setConfirmation] = useState<string>("");
  const [validationError, setValidationError] = useState<string | null>(null);
  const { mutate, isPending, data } = useRegister<RegisterVariables>();

  const serverError = data && !data.success ? messageFrom(data.error) : null;

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (password !== confirmation) {
      setValidationError("Las contraseñas no coinciden.");
      return;
    }
    setValidationError(null);
    mutate({ token, password });
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        p: 2,
        bgcolor: "background.default",
      }}
    >
      <Paper component="form" onSubmit={handleSubmit} elevation={3} sx={{ p: 4, width: "100%", maxWidth: 420 }}>
        <Stack spacing={2}>
          <Typography variant="h5" component="h1">
            Crear cuenta
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Completa tu registro con el enlace de invitación.
          </Typography>

          {!token && (
            <Alert severity="warning" data-testid="register-missing-token">
              Falta el token de invitación en el enlace.
            </Alert>
          )}

          {(validationError || serverError) && (
            <Alert severity="error" data-testid="register-error">
              {validationError ?? serverError}
            </Alert>
          )}

          <TextField
            label="Contraseña"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="new-password"
            required
            fullWidth
          />
          <TextField
            label="Repite la contraseña"
            type="password"
            value={confirmation}
            onChange={(event) => setConfirmation(event.target.value)}
            autoComplete="new-password"
            required
            fullWidth
          />
          <Button type="submit" variant="contained" disabled={isPending || !token} fullWidth>
            {isPending ? "Creando cuenta…" : "Crear cuenta"}
          </Button>
        </Stack>
      </Paper>
    </Box>
  );
}
