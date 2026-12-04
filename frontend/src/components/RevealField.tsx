import Button from "@mui/material/Button";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useEffect, useRef, useState } from "react";

import { describeApiError, revelarCampo } from "../lib/prensa";

const AUTO_HIDE_MS = 10_000;

interface RevealFieldProps {
  entidad: string;
  id: string;
  campo: string;
  masked: string | null;
  label?: string;
}

export function RevealField({ entidad, id, campo, masked, label }: RevealFieldProps) {
  const [value, setValue] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<boolean>(false);
  const [busy, setBusy] = useState<boolean>(false);
  const timer = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timer.current !== null) {
        window.clearTimeout(timer.current);
      }
    };
  }, []);

  const hide = () => {
    if (timer.current !== null) {
      window.clearTimeout(timer.current);
    }
    setValue(null);
    setCopied(false);
  };

  const handleReveal = async () => {
    setBusy(true);
    setError(null);
    try {
      const clear = await revelarCampo(entidad, id, campo);
      setValue(clear);
      if (timer.current !== null) {
        window.clearTimeout(timer.current);
      }
      timer.current = window.setTimeout(() => {
        setValue(null);
        setCopied(false);
      }, AUTO_HIDE_MS);
    } catch (requestError) {
      setError(describeApiError(requestError));
    } finally {
      setBusy(false);
    }
  };

  const handleCopy = async () => {
    if (!value) {
      return;
    }
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
    } catch {
      setError("No se pudo copiar al portapapeles.");
    }
  };

  return (
    <Stack spacing={0.5}>
      {label && (
        <Typography variant="caption" color="text.secondary">
          {label}
        </Typography>
      )}
      <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
        <Typography sx={{ fontFamily: "monospace", wordBreak: "break-all" }}>
          {value ?? masked ?? "—"}
        </Typography>
        {value ? (
          <>
            <Button size="small" onClick={handleCopy}>
              {copied ? "Copiado" : "Copiar"}
            </Button>
            <Button size="small" onClick={hide}>
              Ocultar
            </Button>
          </>
        ) : (
          <Button size="small" onClick={handleReveal} disabled={busy || !masked}>
            {busy ? "Revelando…" : "Revelar"}
          </Button>
        )}
      </Stack>
      {error && (
        <Typography variant="caption" color="error">
          {error}
        </Typography>
      )}
    </Stack>
  );
}
