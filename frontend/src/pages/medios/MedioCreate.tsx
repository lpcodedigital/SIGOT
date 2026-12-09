import Box from "@mui/material/Box";
import { useState } from "react";
import { useNavigate } from "react-router";

import { MedioForm } from "../../components/MedioForm";
import { crearMedio, describeApiError, type MedioPayload } from "../../lib/prensa";

export function MedioCreate() {
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (payload: MedioPayload) => {
    setSubmitting(true);
    setError(null);
    try {
      const medio = await crearMedio(payload);
      navigate(`/prensa/medios/show/${medio.id}`);
    } catch (requestError) {
      setError(describeApiError(requestError));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Box sx={{ maxWidth: 960 }}>
      <MedioForm
        submitting={submitting}
        error={error}
        onSubmit={handleSubmit}
        onCancel={() => navigate("/prensa/medios")}
      />
    </Box>
  );
}
