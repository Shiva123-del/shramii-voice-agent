SELECT t.name, s.slot, cu.name, s.state, s.reason
FROM final_schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN visits v      ON v.id = s.visit_id
JOIN customers cu  ON cu.id = v.customer_id
ORDER BY t.name, s.slot;
