/* ============================================================================
   RENUMERAÇÃO — eventos da virada de 91xx para 21xx
   ----------------------------------------------------------------------------
   Motivo: a maioria dos eventos da base é 0xxx (305) e 9xxx (11). A faixa 2xxx
   está livre nas duas tabelas, então os eventos da virada ficam identificáveis
   de imediato. E a descrição passa a terminar com o divisor (220h / 210h).

   MAPA
     evento 9101 -> 2101   HE 50%    1a quinzena  220h
     evento 9102 -> 2102   HE 50%    2a quinzena  210h
     evento 9103 -> 2103   HE 100%   1a quinzena  220h
     evento 9104 -> 2104   HE 100%   2a quinzena  210h
     evento 9105 -> 2105   ADN      1a quinzena  220h
     evento 9106 -> 2106   ADN      2a quinzena  210h
     evento 9107 -> 2107   DSR      1a quinzena
     evento 9108 -> 2108   DSR      2a quinzena
     fórmula 9110 -> 2110 ... 9141 -> 2141 (mesma sequência)

   A FÓRMULA MUDA TAMBÉM: o texto cita o código do ponto dentro de HR('...') e
   C('...'), então precisa apontar para o código novo.

   ORDEM (respeita as FKs de PFFINANC/AMOVFUNDIA -> PEVENTO)
     1. cria fórmulas novas
     2. cria eventos novos (já apontando para as fórmulas novas)
     3. aponta o movimento (ponto + ficha) para os eventos novos
     4. apaga os eventos antigos
     5. apaga as fórmulas antigas

   COMO RODAR  (sem -v o script PARA — proteção contra rodar por engano)
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i renumerar_eventos_2xxx.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i renumerar_eventos_2xxx.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

/* --------------------------------------------------------------------------
   0) PONTO DE PARTIDA — o que existe hoje
-------------------------------------------------------------------------- */
PRINT '--- 0) estado antes ---';
SELECT 'eventos 91xx' AS item, CAST(COUNT(*) AS varchar) AS n FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%'
UNION ALL SELECT 'formulas 91xx', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%'
UNION ALL SELECT 'ficha usando 91xx', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '91%'
UNION ALL SELECT 'ponto usando 91xx', CAST(COUNT(*) AS varchar) FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND CODEVE LIKE '91%'
UNION ALL SELECT 'eventos 21xx (deve ser 0)', CAST(COUNT(*) AS varchar) FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '21%'
UNION ALL SELECT 'formulas 21xx (deve ser 0)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '21%';

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) FÓRMULAS NOVAS — o texto do cálculo aponta para o evento novo
-------------------------------------------------------------------------- */
INSERT INTO GFORMULA (CODCOLIGADA, APLICACAO, CODIGO, TITULO, CRITICAGLOBAL, INDSELECAO,
                      CODTIPO, LINGUAGEM, ULTALTUSUARIO, ULTALTDATA, TEXTO)
VALUES
  (@COL,'P','2110','HE 50% 1a QUINZENA 220h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2101'') / 60) * (RC / 220) * 1.5'),
  (@COL,'P','2111','HE 50% 2a QUINZENA 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2102'') / 60) * (RC / 210) * 1.5'),
  (@COL,'P','2120','HE 100% 1a QUINZENA 220h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2103'') / 60) * (RC / 220) * 2'),
  (@COL,'P','2121','HE 100% 2a QUINZENA 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2104'') / 60) * (RC / 210) * 2'),
  (@COL,'P','2130','ADN 1a QUINZENA 220h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2105'') / 60) * (RC / 220) * 0.20'),
  (@COL,'P','2131','ADN 2a QUINZENA 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2106'') / 60) * (RC / 210) * 0.20'),
  (@COL,'P','2140','DSR S/ VARIAVEIS 1a QUINZENA',0,0,1,0,'rmlabore',GETDATE(),
   '(C(''2101'') + C(''2103'') + C(''2105'')) / 13 * 2'),
  (@COL,'P','2141','DSR S/ VARIAVEIS 2a QUINZENA',0,0,1,0,'rmlabore',GETDATE(),
   '(C(''2102'') + C(''2104'') + C(''2106'')) / 11 * 5');
PRINT '1) fórmulas criadas: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   2) EVENTOS NOVOS — tipo P (Provento), como os originais da base
      Descrição termina com o divisor: 220h na 1a quinzena, 210h na 2a.
-------------------------------------------------------------------------- */
INSERT INTO PEVENTO (CODCOLIGADA, CODIGO, DESCRICAO, CODIGOCALCULO, PRIORIDADE,
                     FORMULAVALOR, PROVDESCBASE, INCINSS, INCDSR, INCFGTS, INCSALARIO, INATIVO)
VALUES
  (@COL,'2101','HE 50% 1a QUINZENA 220h',     0,1,'2110','P',1,1,1,0,0),
  (@COL,'2102','HE 50% 2a QUINZENA 210h',     0,1,'2111','P',1,1,1,0,0),
  (@COL,'2103','HE 100% 1a QUINZENA 220h',    0,2,'2120','P',1,1,1,0,0),
  (@COL,'2104','HE 100% 2a QUINZENA 210h',    0,2,'2121','P',1,1,1,0,0),
  (@COL,'2105','ADN 1a QUINZENA 220h',        0,3,'2130','P',1,0,1,0,0),
  (@COL,'2106','ADN 2a QUINZENA 210h',        0,3,'2131','P',1,0,1,0,0),
  (@COL,'2107','DSR S/ VARIAVEIS 1a QUINZENA',0,10,'2140','P',1,0,1,0,0),
  (@COL,'2108','DSR S/ VARIAVEIS 2a QUINZENA',0,10,'2141','P',1,0,1,0,0);
PRINT '2) eventos criados: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   3) MOVIMENTO — aponta o que já estava lançado para os eventos novos
      (precisa vir ANTES de apagar os antigos, senão a FK barra)
-------------------------------------------------------------------------- */
UPDATE AMOVFUNDIA SET CODEVE = CASE CODEVE
    WHEN '9101' THEN '2101' WHEN '9102' THEN '2102'
    WHEN '9103' THEN '2103' WHEN '9104' THEN '2104'
    WHEN '9105' THEN '2105' WHEN '9106' THEN '2106'
    WHEN '9107' THEN '2107' WHEN '9108' THEN '2108' END
 WHERE CODCOLIGADA=@COL AND CODEVE LIKE '91%';
PRINT '3a) ponto movido: ' + CAST(@@ROWCOUNT AS varchar);

UPDATE PFFINANC SET CODEVENTO = CASE CODEVENTO
    WHEN '9101' THEN '2101' WHEN '9102' THEN '2102'
    WHEN '9103' THEN '2103' WHEN '9104' THEN '2104'
    WHEN '9105' THEN '2105' WHEN '9106' THEN '2106'
    WHEN '9107' THEN '2107' WHEN '9108' THEN '2108' END
 WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '91%';
PRINT '3b) ficha movida: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   4) E 5) REMOVE OS ANTIGOS
-------------------------------------------------------------------------- */
DELETE FROM PEVENTO  WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%';
PRINT '4) eventos 91xx removidos: ' + CAST(@@ROWCOUNT AS varchar);

DELETE FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%';
PRINT '5) fórmulas 91xx removidas: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   6) CONFERÊNCIA
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 6) estado depois ---';
SELECT 'eventos 91xx (deve ser 0)' AS item, CAST(COUNT(*) AS varchar) AS n FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%'
UNION ALL SELECT 'formulas 91xx (deve ser 0)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%'
UNION ALL SELECT 'eventos 21xx', CAST(COUNT(*) AS varchar) FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '21%'
UNION ALL SELECT 'formulas 21xx', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '21%'
UNION ALL SELECT 'ficha usando 21xx', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '21%'
UNION ALL SELECT 'ponto usando 21xx', CAST(COUNT(*) AS varchar) FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND CODEVE LIKE '21%';

PRINT '';
PRINT '--- eventos 21xx com a fórmula que cada um usa ---';
SELECT RTRIM(E.CODIGO) AS COD, RTRIM(E.DESCRICAO) AS DESCRICAO,
       CAST(E.PROVDESCBASE AS varchar(2)) AS TIPO, E.PRIORIDADE AS PRIO,
       RTRIM(E.FORMULAVALOR) AS FORM,
       LEFT(REPLACE(CAST(F.TEXTO AS varchar(200)),CHAR(13),' '),52) AS CALCULO
  FROM PEVENTO E
  LEFT JOIN GFORMULA F ON F.CODCOLIGADA=E.CODCOLIGADA AND F.APLICACAO='P' AND F.CODIGO=E.FORMULAVALOR
 WHERE E.CODCOLIGADA=@COL AND E.CODIGO LIKE '21%'
 ORDER BY E.CODIGO;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — eventos renumerados para 2xxx.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi alterado. Use -v COMMIT=1.';
END
