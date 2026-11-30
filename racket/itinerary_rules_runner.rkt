#lang racket

(require
 json
 "itinerary_rules_dsl.rkt")


;; ============================================================
;; VOYAMESH ITINERARY RULES DSL RUNNER
;; ============================================================
;;
;; Python sends an Itinerary Rules DSL program through stdin.
;;
;; The DSL interpreter validates the program and this runner
;; returns the interpreted rules as JSON.
;; ============================================================


(define (run)

  ;; Read one DSL expression from Python.
  (define program
    (read))

  ;; Make sure input was received.
  (when (eof-object? program)

    (error
     'voyamesh-itinerary-rules
     "no Itinerary Rules DSL program was provided"))

  ;; Interpret and validate the rules.
  (define rules
    (interpret-itinerary-rules
     program))

  ;; Return machine-readable JSON only.
  (write-json
   rules)

  (newline))


(module+ main
  (run))