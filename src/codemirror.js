/* CodeMirror 5 con lo que usa el editor del track. Vite lo empaqueta en un
 * trozo aparte que solo se descarga al abrir el editor de un ejercicio. */
import CodeMirror from "codemirror";
import "codemirror/lib/codemirror.css";
import "codemirror/mode/python/python.js";
import "codemirror/addon/edit/matchbrackets.js";
import "codemirror/addon/edit/closebrackets.js";
import "codemirror/addon/comment/comment.js";
import "codemirror/addon/selection/active-line.js";

export default CodeMirror;
