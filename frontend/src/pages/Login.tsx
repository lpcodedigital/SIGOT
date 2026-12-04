import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useLogin } from "@refinedev/core";
import { useState, type FormEvent } from "react";

import type { LoginVariables } from "../authProvider";

function messageFrom(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }
  return "No se pudo iniciar sesión.";
}

export function Login() {
  const [email, setEmail] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const { mutate, isPending, data } = useLogin<LoginVariables>();

  const errorMessage = data && !data.success ? messageFrom(data.error) : null;

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    mutate({ email, password });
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
            Iniciar sesión
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Accede con tu cuenta de SIGOT.
          </Typography>

          {errorMessage && (
            <Alert severity="error" data-testid="login-error">
              {errorMessage}
            </Alert>
          )}

          <TextField
            label="Email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="email"
            required
            fullWidth
          />
          <TextField
            label="Contraseña"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
            fullWidth
          />
          <Button type="submit" variant="contained" disabled={isPending} fullWidth>
            {isPending ? "Entrando…" : "Entrar"}
          </Button>
        </Stack>
      </Paper>
    </Box>
  );
}
