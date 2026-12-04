import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import { useOne } from "@refinedev/core";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { MedioForm } from "../../components/MedioForm";
import {
  actualizarMedio,
  describeApiError,
  MEDIOS_RESOURCE,
  type Medio,
  type MedioPayload,
} from "../../lib/prensa";

export function MedioEdit() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { result, query } = useOne<Medio>({ resource: MEDIOS_RESOURCE, id });
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (payload: MedioPayload) => {
    if (!id) {
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await actualizarMedio(id, payload);
      navigate(`/prensa/medios/show/${id}`);
    } catch (requestError) {
      setError(describeApiError(requestError));
    } finally {
      setSubmitting(false);
    }
  };

  if (query.isLoading) {
    return (
      <Box sx={{ display: "flex", justifyContent: "center", py: 6 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (!result) {
    return <Alert severity="error">No se encontró el medio solicitado.</Alert>;
  }

  return (
    <Box sx={{ maxWidth: 960 }}>
      <MedioForm
        initial={result}
        submitting={submitting}
        error={error}
        onSubmit={handleSubmit}
        onCancel={() => navigate(`/prensa/medios/show/${result.id}`)}
      />
    </Box>
  );
}
