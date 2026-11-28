/* ============================================================================
   EVENTOS 210h — recriação com o critério lógico do operador
   ----------------------------------------------------------------------------
   O CRITÉRIO
     0 -> 2   no primeiro dígito:  0082 -> 2082
     9 -> 3   no primeiro dígito:  9xxx -> 3xxx
     o miolo não muda; a descrição recebe " 210h" no fim.

   Por que assim: preserva a identidade de cada verba. Quem olha "2082" sabe na
   hora que é a versão 210h do 0082. Nada que já existia muda de código.

   O QUE É CRIADO (só a 2ª quinzena — a 1ª fica nos tradicionais, intocados)
     2082  HORA EXTRA 50% 210h            (de 0082)
     2083  HORA EXTRA 100% 210h           (de 0083)
     2155  ADICIONAL NOTURNO HORAS NORMAIS 210h   (de 0155)
     2102  DESCANSO SEMANAL REMUNERADO 210h       (de 0102)

   E a fórmula leva o MESMO código do evento — tabelas diferentes, sem conflito:
     evento 2082  ->  GFORMULA 2082
   Assim não há tabela de-para para decorar.

   Os 9xxx e a versão 210h deles (3xxx): nenhum 9xxx em uso pelo cliente depende
   da jornada além do 9000 HORA EXTRA 200%. O critério está documentado abaixo,
   pronto para aplicar quando a Cátia confirmar que ele usa.

   COMO RODAR  (sem -v o script PARA)
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i eventos_210h_criterio.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i eventos_210h_criterio.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

/* --------------------------------------------------------------------------
   0) ESTADO ANTES
-------------------------------------------------------------------------- */
PRINT '--- 0) antes ---';
SELECT 'eventos 91xx (a remover)' AS item, CAST(COUNT(*) AS varchar) AS n FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%'
UNION ALL SELECT 'formulas 91xx (a remover)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%'
UNION ALL SELECT 'eventos 20xx/21xx (deve ser 0)', CAST(COUNT(*) AS varchar) FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '2%'
UNION ALL SELECT 'ficha 91xx', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '91%'
UNION ALL SELECT 'ponto 91xx', CAST(COUNT(*) AS varchar) FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND CODEVE LIKE '91%';

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) FÓRMULAS — código igual ao do evento que ela calcula
      divisor 210 escrito no texto: é ele que impede a fórmula de seguir o
      cadastro do funcionário.
-------------------------------------------------------------------------- */
INSERT INTO GFORMULA (CODCOLIGADA, APLICACAO, CODIGO, TITULO, CRITICAGLOBAL, INDSELECAO,
                      CODTIPO, LINGUAGEM, ULTALTUSUARIO, ULTALTDATA, TEXTO)
VALUES
  (@COL,'P','2082','HORA EXTRA 50% 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2082'') / 60) * (RC / 210) * 1.5'),
  (@COL,'P','2083','HORA EXTRA 100% 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2083'') / 60) * (RC / 210) * 2'),
  (@COL,'P','2155','ADICIONAL NOTURNO HORAS NORMAIS 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2155'') / 60) * (RC / 210) * 0.20'),
  -- DSR sobre as variáveis da 2ª quinzena: 11 dias úteis / 5 repousos (dez/2026)
  (@COL,'P','2102','DESCANSO SEMANAL REMUNERADO 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(C(''2082'') + C(''2083'') + C(''2155'')) / 11 * 5');
PRINT '1) fórmulas criadas: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   2) EVENTOS — 0->2 no primeiro dígito, descrição com " 210h"
      Incidências copiadas do evento de origem (0082/0083/0155/0102)
-------------------------------------------------------------------------- */
INSERT INTO PEVENTO (CODCOLIGADA, CODIGO, DESCRICAO, CODIGOCALCULO, PRIORIDADE,
                     FORMULAVALOR, PROVDESCBASE, INCINSS, INCDSR, INCFGTS, INCSALARIO, INATIVO)
VALUES
  -- de 0082 HORA EXTRA 50%          (INSS 1, DSR 1, FGTS 1)
  (@COL,'2082','HORA EXTRA 50% 210h',              0,1,'2082','P',1,1,1,0,0),
  -- de 0083 HORA EXTRA 100%         (INSS 1, DSR 1, FGTS 1)
  (@COL,'2083','HORA EXTRA 100% 210h',             0,2,'2083','P',1,1,1,0,0),
  -- de 0155 ADICIONAL NOTURNO       (INSS 1, DSR 0, FGTS 1)
  (@COL,'2155','ADICIONAL NOTURNO HORAS NORMAIS 210h',0,3,'2155','P',1,0,1,0,0),
  -- de 0102 DESCANSO SEMANAL REMUN. (INSS 1, DSR 0, FGTS 1)
  (@COL,'2102','DESCANSO SEMANAL REMUNERADO 210h', 0,10,'2102','P',1,0,1,0,0);
PRINT '2) eventos criados: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   3) MOVIMENTO — 1ª quinzena volta para o tradicional, 2ª vai para o 2xxx
-------------------------------------------------------------------------- */
UPDATE AMOVFUNDIA SET CODEVE = CASE CODEVE
    WHEN '9101' THEN '0082'   -- HE 50%  1a -> tradicional (intocado)
    WHEN '9103' THEN '0083'   -- HE 100% 1a -> tradicional
    WHEN '9105' THEN '0155'   -- ADN     1a -> tradicional
    WHEN '9107' THEN '0102'   -- DSR     1a -> tradicional
    WHEN '9102' THEN '2082'   -- HE 50%  2a -> 0->2
    WHEN '9104' THEN '2083'   -- HE 100% 2a -> 0->2
    WHEN '9106' THEN '2155'   -- ADN     2a -> 0->2
    WHEN '9108' THEN '2102'   -- DSR     2a -> 0->2
    END
 WHERE CODCOLIGADA=@COL AND CODEVE LIKE '91%';
PRINT '3a) ponto remapeado: ' + CAST(@@ROWCOUNT AS varchar);

UPDATE PFFINANC SET CODEVENTO = CASE CODEVENTO
    WHEN '9101' THEN '0082'  WHEN '9103' THEN '0083'
    WHEN '9105' THEN '0155'  WHEN '9107' THEN '0102'
    WHEN '9102' THEN '2082'  WHEN '9104' THEN '2083'
    WHEN '9106' THEN '2155'  WHEN '9108' THEN '2102'
    END
 WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '91%';
PRINT '3b) ficha remapeada: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   4) E 5) REMOVE O QUE EU HAVIA CRIADO ANTES
-------------------------------------------------------------------------- */
DELETE FROM PEVENTO  WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%';
PRINT '4) eventos 91xx removidos: ' + CAST(@@ROWCOUNT AS varchar);

DELETE FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%';
PRINT '5) fórmulas 91xx removidas: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   6) CONFERÊNCIA
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 6) depois ---';
SELECT 'eventos 91xx (deve ser 0)' AS item, CAST(COUNT(*) AS varchar) AS n FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%'
UNION ALL SELECT 'formulas 91xx (deve ser 0)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%'
UNION ALL SELECT 'eventos 2xxx (deve ser 4)', CAST(COUNT(*) AS varchar) FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '2___'
UNION ALL SELECT 'formulas 2xxx (deve ser 4)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '2___'
UNION ALL SELECT 'ficha em 2xxx (deve ser 16)', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '2___'
UNION ALL SELECT 'ficha nos tradicionais 12/2026 (deve ser 16)', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND ANOCOMP=2026 AND MESCOMP=12 AND CODEVENTO IN ('0082','0083','0155','0102')
UNION ALL SELECT 'ponto em 2xxx (deve ser 8)', CAST(COUNT(*) AS varchar) FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND CODEVE LIKE '2___'
UNION ALL SELECT 'ponto nos tradicionais dez/26 (deve ser 8)', CAST(COUNT(*) AS varchar) FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND CODEVE IN ('0082','0083','0155','0102') AND DATA BETWEEN '2026-12-01' AND '2026-12-31';

PRINT '';
PRINT '--- os 4 eventos 210h ---';
SELECT RTRIM(E.CODIGO) AS COD, RTRIM(E.DESCRICAO) AS DESCRICAO,
       LEN(RTRIM(E.DESCRICAO)) AS TAM, CAST(E.PROVDESCBASE AS varchar(2)) AS TIPO,
       E.PRIORIDADE AS PRIO, RTRIM(E.FORMULAVALOR) AS FORM,
       LEFT(REPLACE(CAST(F.TEXTO AS varchar(200)),CHAR(13),' '),56) AS CALCULO
  FROM PEVENTO E
  LEFT JOIN GFORMULA F ON F.CODCOLIGADA=E.CODCOLIGADA AND F.APLICACAO='P' AND F.CODIGO=E.FORMULAVALOR
 WHERE E.CODCOLIGADA=@COL AND E.CODIGO LIKE '2%'
 ORDER BY E.CODIGO;

PRINT '';
PRINT '--- origem: os tradicionais seguem intocados ---';
SELECT RTRIM(CODIGO) AS COD, RTRIM(DESCRICAO) AS DESCRICAO,
       CAST(PROVDESCBASE AS varchar(2)) AS TIPO, PRIORIDADE AS PRIO
  FROM PEVENTO WHERE CODCOLIGADA=@COL AND RTRIM(CODIGO) IN ('0082','0083','0155','0102')
 ORDER BY CODIGO;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — eventos 210h criados com o critério 0->2. Tradicionais intocados.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi alterado. Use -v COMMIT=1.';
END
