<?php
// POST-only endpoint to add a company — similar style to register.php
require_once __DIR__ . '/../APP/Serveur/config.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
  http_response_code(405);
  echo 'Method Not Allowed';
  exit;
}

$siret = trim($_POST['siret_company'] ?? '');
$name = trim($_POST['name_company'] ?? '');

if (!preg_match('/^\d{14}$/', $siret)) {
  logMessage('Invalid SIRET provided', $siret, 'error');
  echo 'SIRET invalide — 14 chiffres requis.';
  exit;
}

if ($name === '') {
  logMessage('Empty company name', null, 'error');
  echo 'Le nom de l\'entreprise est requis.';
  exit;
}

try {
  // prevent duplicate SIRET
  $check = $pdo->prepare('SELECT COUNT(*) FROM table_company WHERE siret_company = :siret');
  $check->execute([':siret' => $siret]);
  if ($check->fetchColumn() > 0) {
    logMessage('Company already exists', $siret, 'detail');
    echo 'Entreprise déjà enregistrée.';  
    exit;
  }

  $stmt = $pdo->prepare('INSERT INTO table_company (siret_company, name_company) VALUES (:siret, :name)');
  $stmt->execute([':siret' => $siret, ':name' => $name]);
  logMessage('Company added', ['siret' => $siret, 'name' => $name], 'application');
  echo 'OK';
} catch (PDOException $e) {
  logMessage('Failed to insert company', $e->getMessage(), 'error');
  echo 'Erreur : ' . $e->getMessage();
}

header('Location: index.php');
exit;